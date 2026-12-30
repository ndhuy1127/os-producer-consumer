#!/usr/bin/env python3
"""Record evidence for the multi-printer mode (--printer-demo custom).

Run from the repository root in Ubuntu/WSL:

    python3 scripts/validate_pool.py --out results/week8/printer-pool

Steps: forced rebuild, `make test-pool`, full `make test`, repeated runs, the
browser server test, three sample traces (the demo page can open them without a
server), and ASan/UBSan/LSan and TSan runs of every pool case. Log files in --out
with the same names are overwritten. Exit 1 if any step fails.
"""

import argparse
import glob
import json
import os
import shlex
import sys

from validate_spsc import CFLAGS, SANITIZERS, Recorder, environment, sha256

LOGS = ("build.log", "test-pool.log", "regression.log", "repeat.log", "server.log", "sanitizers.log")
TRACES = {
    "trace-20-users-1-printer.log": "--users 20 --printers 1 --slots 4 --jobs 1 --page-ms 100",
    "trace-20-users-5-printers.log": "--users 20 --printers 5 --slots 4 --jobs 2 --page-ms 100",
    "trace-2-users-5-printers.log": "--users 2 --printers 5 --slots 4 --jobs 4 --page-ms 100 --gap-ms 600",
}


def passes(text):
    return [line for line in text.splitlines()
            if line.startswith(("PASS pool", "Pool ", "Server tests", "Sequential buffer", "Core preset",
                                "Error tests", "CLI/log PASS", "Printer errors", "PASS printer=",
                                "PASS oracle-rejects=", "SPSC tests", "PASS doi chung"))]


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", required=True)
    parser.add_argument("--repeat", type=int, default=20)
    options = parser.parse_args()
    os.makedirs(options.out, exist_ok=True)
    for name in LOGS:
        open(os.path.join(options.out, name), "w", encoding="utf-8").close()
    recorder = Recorder(options.out)
    environment(recorder)
    with open(os.path.join(options.out, "source.sha256"), "a", encoding="utf-8") as handle:
        handle.write(f"{sha256('web/index.html')}  web/index.html\n")

    _, stdout, stderr, _ = recorder.run("build.log", "make -B all cli-tests")
    warnings = [line for line in (stdout + stderr).splitlines() if "warning" in line.lower()]
    recorder.summary["build_warnings"] = len(warnings)
    if warnings:
        recorder.failures.append(f"build warnings: {warnings[:3]}")
    for key, log, command in (
            ("test_pool", "test-pool.log", "make test-pool"),
            ("regression", "regression.log", "make test"),
            ("repeat", "repeat.log", "python3 scripts/check_printer_pool.py --app ./bin/producer-consumer "
                                     + "".join(f"--case {name} " for name in CASE_NAMES)
                                     + f"--repeat {options.repeat}"),
            ("server", "server.log", "python3 scripts/check_demo_server.py")):
        _, stdout, _, elapsed = recorder.run(log, command)
        recorder.summary[key] = passes(stdout)
        recorder.summary.setdefault("elapsed_s", {})[key] = round(elapsed, 1)

    for name, arguments in TRACES.items():
        command = f"./bin/producer-consumer --printer-demo custom {arguments}"
        code, stdout, _, _ = recorder.run("build.log", command)
        with open(os.path.join(options.out, name), "w", encoding="utf-8") as handle:
            handle.write(stdout)
        last = stdout.splitlines()[-1] if stdout else ""
        recorder.summary.setdefault("traces", {})[name] = {"command": command, "exit": code, "summary": last}
        if "verification=PASS" not in last:
            recorder.failures.append(f"trace {name}: verification not PASS")

    os.makedirs("build/san", exist_ok=True)
    sources = " ".join(p for p in sorted(glob.glob("src/*.c")) if "spsc" not in p)
    results = recorder.summary["sanitizers"] = {}
    for name, spec in SANITIZERS.items():
        binary = f"build/san/{name}-pool"
        recorder.run("sanitizers.log", f"gcc {CFLAGS} {spec['flags']} {sources} -o {binary}")
        # The checker requires exit 0 and empty stderr, so any sanitizer report fails it.
        app = shlex.join([*spec["prefix"], f"./{binary}"])
        code, stdout, _, _ = recorder.run(
            "sanitizers.log", ["python3", "scripts/check_printer_pool.py", "--app", app, "--repeat", "3"],
            env=spec["env"])
        results[name] = f"{len(passes(stdout))}/{len(CASE_NAMES)} cases x3, exit {code}"

    recorder.summary["failures"] = recorder.failures
    with open(os.path.join(options.out, "summary.json"), "w", encoding="utf-8") as handle:
        json.dump(recorder.summary, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    print(json.dumps(recorder.summary, ensure_ascii=False, indent=2))
    return 1 if recorder.failures else 0


if __name__ == "__main__":
    from check_printer_pool import CASES
    CASE_NAMES = list(CASES)
    sys.exit(main())
