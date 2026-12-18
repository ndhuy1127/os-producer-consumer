#!/usr/bin/env python3
"""Record Week 8 evidence: package the commit and rerun it from the package.

Run from the root of a fresh clone of the commit under test, for example:

    git clone <repo> /tmp/pc-clone && cd /tmp/pc-clone && git checkout <sha>
    PC_COMMIT=$(git rev-parse HEAD) python3 scripts/validate_week8.py --out <dir>

The script runs `make dist`, checks what the archive contains, extracts it into
an empty directory and runs the build, the regression and stress tests and the
demo commands there, so the result describes the package that would be handed
in, not the working tree. It also records which sources differ from the ones
tested in Week 7 (results/week7/source.sha256); a difference is recorded, not a
failure, because later work may change them. Exit 1 if any step fails.
"""

import argparse
import json
import os
import re
import shlex
import shutil
import sys
import tarfile
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from validate_week7 import Recorder, environment  # noqa: E402

PACKAGE = "dist/os-producer-consumer.tar.gz"
# Local-only or generated paths that must never reach the package.
FORBIDDEN = re.compile(r"(^|/)(AGENTS\.md|CLAUDE\.md|\.claude/|\.env|bin/|build/|dist/|__pycache__/)")
DEMOS = [
    "--printer-demo full",
    "--printer-demo free",
    "--capacity 2 --producers 3 --consumers 2 --items-per-producer 40 --consumer-delay-ms 20 --quiet",
    "--capacity 2 --producers 2 --consumers 5 --items-per-producer 100 --quiet",
    "--help",
]


def package(recorder):
    recorder.run("package.log", "git status --porcelain --untracked-files=all")
    made = recorder.run("package.log", "make dist")
    digest = re.search(r"\b([0-9a-f]{64})\s+" + re.escape(PACKAGE), made.stdout)
    with tarfile.open(PACKAGE, "r:gz") as archive:
        names = archive.getnames()
    forbidden = [name for name in names if FORBIDDEN.search(name)]
    with open(os.path.join(recorder.out, "package.log"), "a", encoding="utf-8") as handle:
        handle.write(f"# archive members: {len(names)}\n")
        handle.write(f"# forbidden members: {forbidden or 'none'}\n\n")
    if forbidden:
        recorder.failures.append(f"package contains local-only files: {forbidden[:5]}")
    recorder.summary["package"] = {"sha256": digest.group(1) if digest else None, "members": len(names),
                                   "forbidden": forbidden,
                                   "n_minus_1": any(name.endswith("/src/spsc_ring.c") for name in names)}
    if not digest:
        recorder.failures.append("make dist printed no sha256")
    # The build and tests must not leave tracked files modified in the clone.
    recorder.summary["clone_clean_after_dist"] = not recorder.run(
        "package.log", "git status --porcelain --untracked-files=no").stdout.strip()


def differing_files(output):
    """Paths that `sha256sum -c --quiet` reports as changed or missing."""
    return sorted(line.rsplit(": FAILED", 1)[0] for line in output.splitlines() if ": FAILED" in line)


def run_package(recorder, root):
    with tarfile.open(PACKAGE, "r:gz") as archive:
        archive.extractall(root, filter="data")
    folder = os.path.join(root, os.listdir(root)[0])
    in_package = f"cd {shlex.quote(folder)} && "
    week7 = recorder.run("package.log", in_package + "sha256sum -c --quiet results/week7/source.sha256",
                         expect=None)
    recorder.summary["source_differs_from_week7"] = differing_files(week7.stdout)
    recorder.summary["source_matches_week7"] = week7.returncode == 0
    if week7.returncode != 0 and not recorder.summary["source_differs_from_week7"]:
        recorder.failures.append("sha256sum -c results/week7/source.sha256 failed without naming a file")
    build = recorder.run("build.log", in_package + "make")
    warnings = [line for line in (build.stdout + build.stderr).splitlines() if "warning" in line.lower()]
    recorder.summary["build_warnings"] = len(warnings)
    if warnings:
        recorder.failures.append(f"build warnings: {warnings[:3]}")
    timings = {}
    for log, target in (("regression.log", "make test"), ("regression.log", "make test-printer"),
                        ("stress.log", "make test-stress"), ("stress.log", "make test-printer-stress")):
        result = recorder.run(log, in_package + target)
        timings[target] = recorder.last_elapsed
        tail = [line for line in result.stdout.splitlines()
                if line.startswith(("Stress PASS", "SUMMARY printer=", "Printer errors PASS", "CLI/log PASS"))]
        recorder.summary.setdefault("results", {})[target] = tail
    recorder.summary["elapsed_s"] = {key: round(value, 1) for key, value in timings.items()}
    for arguments in DEMOS:
        recorder.run("demo.log", in_package + "./bin/producer-consumer " + arguments)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    os.makedirs(args.out, exist_ok=True)
    for name in os.listdir(args.out):
        if name.endswith((".log", ".json", ".sha256")):
            os.remove(os.path.join(args.out, name))
    recorder = TimedRecorder(args.out)
    environment(recorder)
    package(recorder)
    root = tempfile.mkdtemp(prefix="pc-week8.")
    try:
        run_package(recorder, root)
    finally:
        shutil.rmtree(root, ignore_errors=True)
    recorder.summary["failures"] = recorder.failures
    with open(os.path.join(args.out, "summary.json"), "w", encoding="utf-8") as handle:
        json.dump(recorder.summary, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    status = 1 if recorder.failures else 0
    print(f"Week 8 validation completed, exit={status}")
    for failure in recorder.failures:
        print("FAIL", failure)
    return status


class TimedRecorder(Recorder):
    """Recorder that also keeps the elapsed time of the last command."""

    def run(self, log, command, **kwargs):
        import time
        started = time.monotonic()
        result = super().run(log, command, **kwargs)
        self.last_elapsed = time.monotonic() - started
        return result


if __name__ == "__main__":
    sys.exit(main())
