#!/usr/bin/env python3
"""Record evidence for the N - 1 ring (1 producer / 1 consumer, no semaphore).

Run from the repository root in Ubuntu/WSL:

    python3 scripts/validate_spsc.py --out results/week8/n-minus-1

Steps: clean build, `make test-spsc`, full `make test`, repeated thread runs,
demo runs, ASan/UBSan and TSan builds of the ring, and two deliberately broken
controls (all N cells without a count; plain size_t indices) that must be
caught. Every command, its output and exit code go to log files in --out; the
script exits 1 if any checked step fails.
"""

import argparse
import datetime
import hashlib
import json
import os
import platform
import re
import shlex
import subprocess
import sys
import time

SOURCES = sorted(
    os.path.join(folder, name)
    for folder in ("src", "include", "tests", "scripts", "examples")
    for name in os.listdir(folder)
    if name.endswith((".c", ".h", ".py"))
) + ["Makefile"]
RING = ["src/spsc_ring.c", "src/spsc_run.c"]
CFLAGS = "-std=c11 -Wall -Wextra -Wpedantic -O1 -g -pthread -Iinclude"
SANITIZERS = {
    "asan-ubsan": dict(
        flags="-fsanitize=address,undefined -fno-sanitize-recover=undefined",
        env={"ASAN_OPTIONS": "detect_leaks=1:halt_on_error=1",
             "UBSAN_OPTIONS": "halt_on_error=1:print_stacktrace=1"},
        prefix=[]),
    "tsan": dict(
        flags="-fsanitize=thread",
        env={"TSAN_OPTIONS": "halt_on_error=1"},
        # High-entropy ASLR breaks TSan on recent kernels; see docs/run-guide.md.
        prefix=["setarch", platform.machine(), "-R"]),
}
DEMO_RUNS = [
    ("fast-4", "--slots 4 --items 100000", 0),
    ("fast-2", "--slots 2 --items 100000", 0),
    ("big-1024", "--slots 1024 --items 1000000", 0),
    ("slow-consumer", "--slots 4 --items 30 --consumer-delay-ms 5", 0),
    ("slow-producer", "--slots 4 --items 20 --producer-delay-ms 5", 0),
    ("no-data", "--slots 2 --items 0", 0),
    ("slots-1", "--slots 1", 2),
    ("bad-flag", "--capacity 4", 2),
    ("help", "--help", 0),
]


class Recorder:
    def __init__(self, out):
        self.out = out
        self.failures = []
        self.summary = {}

    def run(self, log, command, timeout=900, env=None, expect=0, prefix=None):
        """Run and log a command; expect=None records it without checking the exit code.
        A timeout is recorded as exit code 'timeout' instead of raising."""
        merged = dict(os.environ, **(env or {}))
        if isinstance(command, str):
            command = shlex.split(command)
        command = (prefix or []) + command
        started = time.monotonic()
        try:
            result = subprocess.run(command, capture_output=True, text=True, encoding="utf-8",
                                    errors="replace", env=merged, timeout=timeout)
            code, stdout, stderr = result.returncode, result.stdout, result.stderr
        except subprocess.TimeoutExpired as expired:
            code = "timeout"
            stdout = (expired.stdout or b"").decode("utf-8", "replace") if isinstance(expired.stdout, bytes) \
                else (expired.stdout or "")
            stderr = (expired.stderr or b"").decode("utf-8", "replace") if isinstance(expired.stderr, bytes) \
                else (expired.stderr or "")
        elapsed = time.monotonic() - started
        with open(os.path.join(self.out, log), "a", encoding="utf-8") as handle:
            if env:
                handle.write("env: " + " ".join(f"{k}={v}" for k, v in env.items()) + "\n")
            handle.write(f"$ {shlex.join(command)}\n")
            handle.write(stdout)
            if stderr:
                handle.write("[stderr]\n" + stderr)
            handle.write(f"exit_code={code} elapsed_s={elapsed:.2f}\n\n")
        if expect is not None and code != expect:
            self.failures.append(f"{log}: {shlex.join(command)} -> exit {code}")
        return code, stdout, stderr, elapsed


def sha256(path):
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def git(*arguments):
    return subprocess.run(["git", *arguments], capture_output=True, text=True).stdout.strip()


def environment(recorder):
    now = datetime.datetime.now(datetime.timezone.utc)
    saigon = now.astimezone(datetime.timezone(datetime.timedelta(hours=7)))
    changed = [line for line in git("status", "--porcelain").splitlines() if line]
    lines = [
        f"date_utc={now:%Y-%m-%d %H:%M:%S}",
        f"date_asia_saigon={saigon:%Y-%m-%d %H:%M:%S}",
        f"platform={platform.platform()}",
        f"machine={platform.machine()}",
        f"python={platform.python_version()}",
    ]
    for label, command in (("gcc", ["gcc", "--version"]), ("make", ["make", "--version"])):
        output = subprocess.run(command, capture_output=True, text=True).stdout.splitlines()
        lines.append(f"{label}={output[0] if output else 'unknown'}")
    lines.append(f"branch={git('branch', '--show-current')}")
    lines.append(f"head={git('rev-parse', 'HEAD')}")
    lines.append(f"working_tree_changes={len(changed)}")
    with open(os.path.join(recorder.out, "environment.log"), "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")
        handle.write("# git status --porcelain (excluding results/):\n")
        for line in changed:
            if "results/" not in line:
                handle.write(line + "\n")
    with open(os.path.join(recorder.out, "source.sha256"), "w", encoding="utf-8") as handle:
        for path in SOURCES:
            handle.write(f"{sha256(path)}  {path}\n")
    recorder.summary["environment"] = lines


def build_and_test(recorder):
    recorder.run("build.log", "make clean")
    code, stdout, stderr, _ = recorder.run("build.log", "make all thread-demo spsc-demo spsc-test")
    warnings = [line for line in (stdout + stderr).splitlines() if "warning" in line.lower()]
    recorder.summary["build_warnings"] = len(warnings)
    if warnings:
        recorder.failures.append(f"build warnings: {warnings[:3]}")

    _, stdout, _, elapsed = recorder.run("test-spsc.log", "make test-spsc", timeout=300)
    recorder.summary["test_spsc"] = [line for line in stdout.splitlines()
                                     if line.startswith(("PASS", "FAIL", "SPSC tests", "verification="))]
    recorder.summary.setdefault("elapsed_s", {})["make test-spsc"] = round(elapsed, 1)

    _, stdout, _, elapsed = recorder.run("regression.log", "make test", timeout=900)
    recorder.summary["regression"] = [
        line for line in stdout.splitlines()
        if line.startswith(("Sequential buffer tests", "Core preset tests", "Error tests", "CLI/log PASS",
                            "Printer errors PASS", "PASS printer=", "PASS oracle-rejects=", "SPSC tests",
                            "PASS doi chung", "FAIL doi chung"))]
    recorder.summary["elapsed_s"]["make test"] = round(elapsed, 1)


def repeat_threads(recorder, runs):
    passed = 0
    for _ in range(runs):
        code, stdout, _, _ = recorder.run("repeat.log", "./bin/spsc-test threads", timeout=120, expect=None)
        if code == 0 and "SPSC tests: PASS" in stdout:
            passed += 1
    recorder.summary["repeat_threads"] = f"{passed}/{runs}"
    if passed != runs:
        recorder.failures.append(f"spsc-test threads passed {passed}/{runs}")


def field(text, name):
    match = re.search(rf"\b{name}=(\d+)", text)
    return int(match.group(1)) if match else None


def demos(recorder):
    rows = []
    for name, arguments, expect in DEMO_RUNS:
        code, stdout, _, elapsed = recorder.run("demo.log", f"./bin/spsc-demo {arguments}", timeout=120,
                                                expect=expect)
        row = {"name": name, "args": arguments, "exit": code, "elapsed_s": round(elapsed, 2)}
        if expect == 0 and name != "help":
            for key in ("slots", "items", "consumed", "fifo_errors", "stop", "producer_max_used",
                        "consumer_max_used", "full_waits", "empty_waits", "final_empty"):
                row[key] = field(stdout, key)
            row["verification"] = "PASS" if "verification=PASS" in stdout else "FAIL"
            if row["verification"] != "PASS":
                recorder.failures.append(f"demo {name}: verification not PASS")
        rows.append(row)
    by_name = {row["name"]: row for row in rows}
    slow = by_name["slow-consumer"]
    if not (slow.get("full_waits") and slow.get("producer_max_used") == 3):
        recorder.failures.append("slow-consumer demo did not reach a full ring of N - 1 = 3 items")
    if not by_name["slow-producer"].get("empty_waits"):
        recorder.failures.append("slow-producer demo did not reach an empty ring")
    recorder.summary["demo"] = rows


def sanitizers(recorder):
    os.makedirs("build/san", exist_ok=True)
    results = {}
    for name, spec in SANITIZERS.items():
        test_bin, demo_bin = f"build/san/{name}-spsc-test", f"build/san/{name}-spsc-demo"
        flags = f"{CFLAGS} {spec['flags']}"
        recorder.run("sanitizers.log", f"gcc {flags} {' '.join(RING)} tests/test_spsc.c -o {test_bin}")
        recorder.run("sanitizers.log", f"gcc {flags} {' '.join(RING)} examples/spsc_demo.c -o {demo_bin}")
        commands = [f"./{test_bin} all",
                    f"./{demo_bin} --slots 4 --items 200000",
                    f"./{demo_bin} --slots 2 --items 50000",
                    f"./{demo_bin} --slots 4 --items 30 --consumer-delay-ms 2"]
        clean = 0
        for command in commands:
            code, _, stderr, _ = recorder.run("sanitizers.log", command, timeout=600, env=spec["env"],
                                              prefix=spec["prefix"])
            if code == 0 and not stderr.strip():
                clean += 1
            else:
                recorder.failures.append(f"{name}: {command} -> exit {code}, stderr {stderr[:120]!r}")
        results[name] = f"{clean}/{len(commands)}"
    recorder.summary["sanitizers"] = results


def controls(recorder):
    summary = {}
    # 1. Using all N cells without a count: the sequential tests must fail.
    code, stdout, stderr, _ = recorder.run("controls.log", "./bin/spsc-fault-test sequential", timeout=60,
                                           expect=None)
    failed_checks = len([line for line in stderr.splitlines() if line.startswith("FAIL ")])
    summary["all_slots_without_count"] = {"exit": code, "failed_checks": failed_checks,
                                          "first": next((l for l in stderr.splitlines() if l.startswith("FAIL ")),
                                                        "")}
    if code == 0 or failed_checks == 0:
        recorder.failures.append("control all-slots: defect not detected")

    # 2. Plain size_t indices: TSan must report a data race. Built with -O0 so that
    # every access to in/out really reaches memory; with -O1 GCC keeps them in
    # registers, the spin loops never touch memory and both threads hang without
    # any racing access for TSan to see (step 3 shows the same effect at -O2).
    tsan = SANITIZERS["tsan"]
    binary = "build/san/tsan-plain-control"
    recorder.run("controls.log", f"gcc -std=c11 -O0 -g -pthread -fsanitize=thread tests/spsc_plain_control.c "
                                 f"-o {binary}")
    code, _, stderr, _ = recorder.run("controls.log", f"./{binary} 20000", timeout=120, env=tsan["env"],
                                      prefix=tsan["prefix"], expect=None)
    race = "WARNING: ThreadSanitizer: data race" in stderr
    summary["plain_indices_tsan_O0"] = {"exit": code, "data_race_reported": race}
    if not race:
        recorder.failures.append("control plain indices: TSan did not report a data race")

    # 3. Same plain program without sanitizer: observation only, not a pass/fail check.
    for level in ("-O2", "-O0"):
        binary = f"build/san/plain-control{level}"
        recorder.run("controls.log", f"gcc -std=c11 {level} -pthread tests/spsc_plain_control.c -o {binary}")
        code, stdout, _, elapsed = recorder.run("controls.log", f"./{binary} 1000000", timeout=10, expect=None)
        summary[f"plain_indices{level}"] = {"exit": code, "elapsed_s": round(elapsed, 2),
                                            "output": stdout.strip()}
    # Machine code of the -O2 wait loops, to see why the run never ends: a
    # backward jump whose loop body reads no memory cannot observe the other thread.
    for function in ("producer", "consumer"):
        summary[f"plain_indices-O2_{function}_register_only_loops"] = register_only_loops(
            recorder, "build/san/plain-control-O2", function)
    recorder.summary["controls"] = summary


def register_only_loops(recorder, binary, function):
    listing = subprocess.run(["objdump", "-d", "--no-show-raw-insn", binary], capture_output=True,
                             text=True).stdout
    body = listing.split(f"<{function}>:", 1)[-1].split("\n\n", 1)[0]
    with open(os.path.join(recorder.out, "controls.log"), "a", encoding="utf-8") as handle:
        handle.write(f"$ objdump -d --no-show-raw-insn {binary}   # only <{function}>\n{body.strip()}\n\n")
    instructions = []
    for line in body.splitlines():
        match = re.match(r"\s*([0-9a-f]+):\s+(.*)", line)
        if match:
            instructions.append((int(match.group(1), 16), match.group(2).strip()))
    loops = []
    for address, text in instructions:
        jump = re.match(r"j\w+\s+([0-9a-f]+)\b", text)
        if not jump or int(jump.group(1), 16) > address:
            continue
        loop = [t for a, t in instructions if int(jump.group(1), 16) <= a <= address]
        if not any("(" in t or t.startswith("call") for t in loop):
            loops.append(" ; ".join(loop))
    return loops


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", required=True)
    parser.add_argument("--repeat", type=int, default=20)
    options = parser.parse_args()
    os.makedirs(options.out, exist_ok=True)
    for name in os.listdir(options.out):
        if name.endswith((".log", ".json", ".sha256")):
            os.remove(os.path.join(options.out, name))
    recorder = Recorder(options.out)
    environment(recorder)
    build_and_test(recorder)
    repeat_threads(recorder, options.repeat)
    demos(recorder)
    sanitizers(recorder)
    controls(recorder)
    recorder.summary["failures"] = recorder.failures
    with open(os.path.join(options.out, "summary.json"), "w", encoding="utf-8") as handle:
        json.dump(recorder.summary, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    print(json.dumps(recorder.summary, ensure_ascii=False, indent=2))
    return 1 if recorder.failures else 0


if __name__ == "__main__":
    sys.exit(main())
