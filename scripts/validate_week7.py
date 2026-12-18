#!/usr/bin/env python3
"""Record Week 7 evidence: clean build, regression, repeated runs and sanitizers.

Run from the root of a clean copy of the commit under test, for example:

    python3 scripts/validate_week7.py --out results/week7

Every command, its output and its exit code are written to the log files in
--out. The script exits 1 if any step fails, so a failing step cannot be
mistaken for a passing one.
"""

import argparse
import datetime
import hashlib
import json
import os
import platform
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
CORE_RUNS = [
    ("T06a", "--capacity 3 --producers 3 --consumers 2 --items-per-producer 100"),
    ("T06b", "--capacity 2 --producers 2 --consumers 5 --items-per-producer 100"),
    ("T09a", "--capacity 1 --consumers 4 --items-per-producer 0"),
    ("T04-multi", "--capacity 2 --producers 3 --consumers 2 --items-per-producer 40 --consumer-delay-ms 20"),
    ("64P64C", "--capacity 64 --producers 64 --consumers 64 --items-per-producer 100"),
]
PRINTER_RUNS = ["one", "empty", "full", "free"]
SANITIZERS = {
    "asan-ubsan-lsan": dict(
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


class Recorder:
    def __init__(self, out):
        self.out = out
        self.failures = []
        self.summary = {}

    def run(self, log, command, timeout=900, env=None, expect=0, keep_output=True):
        """Run and log a command; expect=None records it without checking the exit code."""
        merged = dict(os.environ, **(env or {}))
        started = time.monotonic()
        result = subprocess.run(command, shell=isinstance(command, str), capture_output=True,
                                text=True, encoding="utf-8", errors="replace", env=merged,
                                timeout=timeout)
        elapsed = time.monotonic() - started
        shown = command if isinstance(command, str) else shlex.join(command)
        with open(os.path.join(self.out, log), "a", encoding="utf-8") as handle:
            if env:
                handle.write("env: " + " ".join(f"{k}={v}" for k, v in env.items()) + "\n")
            handle.write(f"$ {shown}\n")
            if keep_output:
                handle.write(result.stdout)
                if result.stderr:
                    handle.write("[stderr]\n" + result.stderr)
            else:
                last = result.stdout.strip().splitlines()[-1:] or [""]
                handle.write(f"[last stdout line] {last[0]}\n")
                handle.write(f"[stderr] {'empty' if not result.stderr else result.stderr}\n")
            handle.write(f"exit_code={result.returncode} elapsed_s={elapsed:.2f}\n\n")
        if expect is not None and result.returncode != expect:
            self.failures.append(f"{log}: {shown} -> exit {result.returncode}")
        return result


def sha256(path):
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def environment(recorder):
    now = datetime.datetime.now(datetime.timezone.utc)
    saigon = now.astimezone(datetime.timezone(datetime.timedelta(hours=7)))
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
    commit = os.environ.get("PC_COMMIT", "unknown")
    lines.append(f"commit={commit}")
    with open(os.path.join(recorder.out, "environment.log"), "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")
    with open(os.path.join(recorder.out, "source.sha256"), "w", encoding="utf-8") as handle:
        for path in SOURCES:
            handle.write(f"{sha256(path)}  {path}\n")
    recorder.summary["environment"] = lines


def build_and_regress(recorder):
    recorder.run("build.log", "make clean")
    build = recorder.run("build.log", "make all thread-demo pc-test pc-error-test cli-tests")
    warnings = [line for line in (build.stdout + build.stderr).splitlines() if "warning" in line.lower()]
    recorder.summary["build_warnings"] = len(warnings)
    if warnings:
        recorder.failures.append(f"build warnings: {warnings[:3]}")
    recorder.run("build.log", "./bin/thread-demo")
    test = recorder.run("regression.log", "make test")
    tail = [line for line in test.stdout.splitlines()
            if line.startswith(("Sequential buffer tests", "Core preset tests", "Error tests",
                                "CLI/log PASS", "Printer errors PASS", "PASS printer=",
                                "PASS oracle-rejects="))]
    recorder.summary["regression"] = tail
    stress = recorder.run("stress.log", "make test-stress")
    recorder.summary["stress"] = [line for line in stress.stdout.splitlines() if line.startswith("Stress")]


def printer_runs(recorder, repeat):
    traces = recorder.run("printer-traces.log", "python3 scripts/check_printer_demo.py --trace "
                          "--scenario one --scenario empty --scenario full --scenario free")
    recorder.summary["printer_traces"] = [line for line in traces.stdout.splitlines()
                                          if line.startswith("PASS printer=")]
    stress = recorder.run("printer-stress.log", "python3 scripts/check_printer_demo.py --scenario empty "
                          f"--scenario full --scenario free --repeat {repeat}", timeout=1800)
    recorder.summary["printer_stress"] = [line for line in stress.stdout.splitlines()
                                          if line.startswith("SUMMARY")]


CONTROLS = {
    # A sanitizer that cannot report anything proves nothing: each control has
    # a deliberate defect and must make the tool fail with its own report.
    "asan-ubsan-lsan": ("leak", "#include <stdlib.h>\nvoid *volatile keep;\n"
                        "int main(void){ keep = malloc(64); keep = 0; return 0; }\n",
                        "LeakSanitizer: detected memory leaks"),
    "tsan": ("race", "#include <pthread.h>\nint shared;\n"
             "static void *work(void *a){ (void)a; for (int i = 0; i < 100000; ++i) ++shared; return 0; }\n"
             "int main(void){ pthread_t t; pthread_create(&t, 0, work, 0); work(0);\n"
             "  pthread_join(t, 0); return shared == 0; }\n",
             "WARNING: ThreadSanitizer: data race"),
}


def control(recorder, workdir, name, config):
    label, code, expected = CONTROLS[name]
    source = os.path.join(workdir, f"control-{label}.c")
    binary = os.path.join(workdir, f"control-{label}-{name}")
    with open(source, "w", encoding="utf-8") as handle:
        handle.write(code)
    recorder.run("sanitizers.log", f"cc -g -O1 -pthread {config['flags']} {source} -o {binary}")
    with open(os.path.join(recorder.out, "sanitizers.log"), "a", encoding="utf-8") as handle:
        handle.write(f"# control {label}: deliberate defect, the sanitizer must fail and report it\n")
    result = recorder.run("sanitizers.log", [*config["prefix"], binary], env=config["env"],
                          keep_output=False, expect=None, timeout=120)
    detected = result.returncode != 0 and expected in result.stderr
    if not detected:
        recorder.failures.append(f"{name} control {label}: defect not reported")
    return "detected" if detected else "MISSED"


def sanitizers(recorder, workdir):
    core = "src/buffer.c src/pc_queue.c src/pc.c"
    results = {}
    controls = {}
    for name, config in SANITIZERS.items():
        app = os.path.join(workdir, f"pc-{name}")
        unit = os.path.join(workdir, f"pc-test-{name}")
        base = f"cc -Iinclude -std=c11 -Wall -Wextra -Wpedantic -g -O1 -pthread -fno-omit-frame-pointer {config['flags']}"
        recorder.run("sanitizers.log", f"{base} src/*.c -o {app}")
        recorder.run("sanitizers.log", f"{base} {core} tests/test_pc.c -o {unit}")
        passed = total = 0
        runs = [("pc-test-all", [unit, "all"])]
        runs += [(label, [app, *shlex.split(args), "--quiet"]) for label, args in CORE_RUNS]
        runs += [(f"printer-{scenario}", [app, "--printer-demo", scenario]) for scenario in PRINTER_RUNS]
        for label, command in runs:
            total += 1
            result = recorder.run("sanitizers.log", [*config["prefix"], *command], env=config["env"],
                                  keep_output=False, timeout=600)
            if result.returncode == 0 and not result.stderr:
                passed += 1
            elif result.returncode == 0:
                recorder.failures.append(f"{name} {label}: stderr not empty")
        results[name] = f"{passed}/{total}"
        controls[name] = control(recorder, workdir, name, config)
    recorder.summary["sanitizers"] = results
    recorder.summary["sanitizer_controls"] = controls


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", required=True, help="Directory for the evidence logs")
    parser.add_argument("--printer-repeat", type=int, default=20)
    parser.add_argument("--workdir", default="/tmp", help="Where sanitizer binaries are written")
    options = parser.parse_args()
    os.makedirs(options.out, exist_ok=True)
    for name in ("build.log", "regression.log", "stress.log", "printer-traces.log",
                 "printer-stress.log", "sanitizers.log"):
        open(os.path.join(options.out, name), "w").close()
    recorder = Recorder(options.out)
    environment(recorder)
    build_and_regress(recorder)
    printer_runs(recorder, options.printer_repeat)
    sanitizers(recorder, options.workdir)
    recorder.summary["failures"] = recorder.failures
    with open(os.path.join(options.out, "test-summary.json"), "w", encoding="utf-8") as handle:
        json.dump(recorder.summary, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    status = 1 if recorder.failures else 0
    print(json.dumps(recorder.summary, ensure_ascii=False, indent=2))
    print(f"Week 7 validation completed, exit={status}")
    return status


if __name__ == "__main__":
    sys.exit(main())
