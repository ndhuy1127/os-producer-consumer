#!/usr/bin/env python3
"""Check the printer CLI and replay actual events from its trace."""

import argparse
from collections import Counter, deque
import os
import subprocess


JOBS = {
    "J01": ("A", "BaoCao.pdf", "8"),
    "J02": ("B", "DeCuong.pdf", "2"),
    "J03": ("C", "BaiTap.pdf", "3"),
    "J04": ("A", "PhuLuc.pdf", "1"),
}
EVENT_LABELS = {
    "WAIT_SLOT": "CHỜ CHỖ TRỐNG",
    "WAIT_ITEM": "MÁY CHỜ LỆNH",
    "ENQUEUE": "ĐÃ GỬI",
    "DEQUEUE": "ĐÃ LẤY LỆNH",
    "PRINT_START": "BẮT ĐẦU IN",
    "PRINT_DONE": "IN XONG",
    "STOP_ENQUEUE": "GỬI STOP",
    "STOP_DEQUEUE": "NHẬN STOP",
}
APP = "./bin/producer-consumer"
HOOK = "./bin/main-hook-test"
SCENARIOS = ("one", "empty", "full", "free")
ALL_SENDERS = ("full", "free")


def execute(binary, args, expected=0, mode=""):
    env = dict(os.environ, PC_MAIN_TEST_MODE=mode)
    run = subprocess.run([binary, *args], env=env, capture_output=True, text=True,
                         encoding="utf-8", timeout=10)
    assert run.returncode == expected, (args, mode, run.returncode, run.stdout, run.stderr)
    return run


def fields(line):
    pairs = [word.split("=", 1) for word in line.split()]
    result = dict(pairs)
    assert len(result) == len(pairs), line
    return result


def verify_trace(scenario, output):
    lines = output.splitlines()
    assert lines[-1].startswith("printer: "), lines[-1]
    summary = fields(lines[-1].removeprefix("printer: "))
    events = []
    queue = deque()
    enqueued, dequeued, completed = [], [], []
    started = None
    last_op = 0
    for index, line in enumerate(lines[:-1], 1):
        metadata, label = line.split(" | ", 1)
        event = fields(metadata)
        name, job = event["event"], event["id"]
        timestamp = int(event["t_ms"])
        assert label == EVENT_LABELS.get(name), line
        assert timestamp >= 0 and int(event["event_seq"]) == index, line
        assert (event["user"], event["file"], event["pages"]) == JOBS.get(job, ("-", "-", "-")), line
        events.append((name, job))

        if name in ("ENQUEUE", "STOP_ENQUEUE", "DEQUEUE", "STOP_DEQUEUE"):
            is_stop = name.startswith("STOP_")
            assert (job == "-") if is_stop else job in JOBS, line
            if name.endswith("ENQUEUE"):
                enqueue_seq = len(enqueued) + 1
                queue.append((job, enqueue_seq))
                enqueued.append(job)
            else:
                assert started is None and queue, line
                popped, enqueue_seq = queue.popleft()
                assert popped == job, (popped, line)
                dequeued.append(job)
            last_op += 1
            assert int(event["op_seq"]) == last_op and int(event["enqueue_seq"]) == enqueue_seq, line
            assert int(event["capacity"]) == 2 and int(event["count_after"]) == len(queue) <= 2, line
        elif name == "PRINT_START":
            assert job in JOBS and started is None and dequeued and dequeued[-1] == job, line
            started = (job, timestamp)
        elif name == "PRINT_DONE":
            assert started and started[0] == job, line
            assert timestamp - started[1] >= 200 * int(JOBS[job][2]), line
            completed.append(job)
            started = None
        elif name == "WAIT_SLOT":
            assert job in JOBS, line
            if scenario == "full" and job == "J04":
                assert list(queue) == [("J02", 2), ("J03", 3)], line
                assert started and started[0] == "J01", line
        else:
            assert name == "WAIT_ITEM" and job == "-", line

    if scenario == "free":
        # No milestones: any interleaving of the senders is valid, but each job
        # appears once and sender A still submits J01 before J04.
        expected_jobs = enqueued[:-1]
        assert sorted(expected_jobs) == list(JOBS), enqueued
        assert expected_jobs.index("J01") < expected_jobs.index("J04"), enqueued
    else:
        expected_jobs = list(JOBS) if scenario == "full" else ["J01"]
    assert enqueued == dequeued == [*expected_jobs, "-"], (enqueued, dequeued)
    assert completed == expected_jobs and not queue and started is None, (completed, queue)
    if scenario == "empty":
        assert events.index(("WAIT_ITEM", "-")) < events.index(("ENQUEUE", "J01")), events
    if scenario == "full":
        order = [("PRINT_START", "J01"), ("ENQUEUE", "J02"), ("ENQUEUE", "J03"),
                 ("WAIT_SLOT", "J04"), ("PRINT_DONE", "J01"), ("DEQUEUE", "J02"),
                 ("ENQUEUE", "J04"), ("DEQUEUE", "J03")]
        positions = [events.index(key) for key in order]
        assert positions == sorted(positions), events

    expected_workers = "3P/1C" if scenario in ALL_SENDERS else "1P/1C"
    expected_pages = sum(int(JOBS[job][2]) for job in expected_jobs)
    assert summary == dict(documents=str(len(expected_jobs)), pages=str(expected_pages), final_count="0",
                           stop_enqueued="1", stop_dequeued="1", created=expected_workers,
                           joined=expected_workers, verification="PASS", run_status="0"), summary
    summary["order"] = ",".join(completed)
    summary["wait_slot"] = sum(name == "WAIT_SLOT" for name, _ in events)
    return summary


def find_line(lines, event, job):
    matches = [i for i, line in enumerate(lines) if f" event={event} " in line and f" id={job} " in line]
    assert len(matches) == 1, (event, job, matches)
    return matches[0]


def set_fields(line, **values):
    words = line.split(" ")
    for key, value in values.items():
        positions = [i for i, word in enumerate(words) if word.startswith(f"{key}=")]
        assert len(positions) == 1, (key, line)
        words[positions[0]] = f"{key}={value}"
    return " ".join(words)


def job_fields(job):
    user, file, pages = JOBS[job]
    return dict(id=job, user=user, file=file, pages=pages)


def verify_oracle_rejects(full_output):
    """A replay oracle that cannot fail proves nothing: corrupt a real full trace
    in several ways and require each corrupted copy to be rejected."""
    original = full_output.splitlines()

    def fifo_swap(lines):
        first, second = find_line(lines, "DEQUEUE", "J02"), find_line(lines, "DEQUEUE", "J03")
        lines[first] = set_fields(lines[first], **job_fields("J03"))
        lines[second] = set_fields(lines[second], **job_fields("J02"))

    def over_capacity(lines):
        index = find_line(lines, "ENQUEUE", "J03")
        lines[index] = set_fields(lines[index], count_after="3")

    def print_order(lines):
        index = find_line(lines, "PRINT_DONE", "J02")
        lines[index] = set_fields(lines[index], **job_fields("J03"))

    def wrong_sender(lines):
        index = find_line(lines, "ENQUEUE", "J04")
        lines[index] = set_fields(lines[index], user="B")

    def short_print(lines):
        index = find_line(lines, "PRINT_DONE", "J01")
        lines[index] = set_fields(lines[index], t_ms="1")

    def summary_pages(lines):
        lines[-1] = lines[-1].replace("pages=14", "pages=13")

    for mutation in (fifo_swap, over_capacity, print_order, wrong_sender, short_print, summary_pages):
        lines = list(original)
        mutation(lines)
        assert lines != original, mutation.__name__
        try:
            verify_trace("full", "\n".join(lines) + "\n")
        except AssertionError:
            print(f"PASS oracle-rejects={mutation.__name__}")
            continue
        raise AssertionError(f"oracle accepted corrupted trace: {mutation.__name__}")


def verify_errors():
    invalid = [
        ["--printer-demo"],
        ["--printer-demo", "unknown"],
        ["--printer-demo=one"],
        ["--printer-demo", "empty", "--printer-demo", "one"],
        ["--printer-demo", "full", "--quiet"],
        ["--printer-demo", "free", "--capacity", "2"],
        ["--capacity", "2", "--printer-demo", "one"],
    ]
    for args in invalid:
        for binary in (APP, HOOK):
            run = execute(binary, args, expected=2, mode="forbid")
            assert not run.stdout and run.stderr.startswith("CLI:"), (args, run)
    assert "--printer-demo one|empty|full|free" in execute(HOOK, ["--help"], mode="forbid").stdout

    for failing_create in range(1, 5):
        run = execute(HOOK, ["--printer-demo", "full"], expected=1, mode=f"printer-create-{failing_create}")
        assert "pthread_create" in run.stderr, run.stderr
        summary = fields(run.stdout.splitlines()[-1].removeprefix("printer: "))
        workers = f"{max(0, failing_create - 2)}P/{int(failing_create > 1)}C"
        assert summary["created"] == summary["joined"] == workers, summary
        assert summary["final_count"] == "0" and summary["verification"] == "FAIL", summary
        assert summary["stop_enqueued"] == summary["stop_dequeued"] == str(int(failing_create > 1)), summary
        assert summary["run_status"] == "1", summary
        print(f"PASS printer-create-{failing_create} joined={workers} exit=1")

    with open("/dev/full", "wb") as output:
        run = subprocess.run([APP, "--printer-demo", "one"], stdout=output, stderr=subprocess.PIPE,
                             encoding="utf-8", timeout=10)
    assert run.returncode == 1 and run.stderr.startswith("printer demo: log output failed:"), run
    print("PASS printer-output-error exit=1")
    print(f"Printer errors PASS: invalid={len(invalid)} (production+hook), help=1, create_errors=4, output_errors=1")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scenario", choices=SCENARIOS, action="append",
                        help="Run only the selected scenarios")
    parser.add_argument("--repeat", type=int, default=1, help="Run each selected scenario this many times")
    parser.add_argument("--trace", action="store_true", help="Print the actual trace before each result")
    options = parser.parse_args()
    assert options.repeat >= 1, "--repeat must be positive"
    full_output = None
    for scenario in options.scenario or SCENARIOS:
        orders, waits = Counter(), Counter()
        for attempt in range(1, options.repeat + 1):
            run = execute(APP, ["--printer-demo", scenario])
            assert not run.stderr, run.stderr
            summary = verify_trace(scenario, run.stdout)
            if scenario == "full":
                full_output = run.stdout
            orders[summary["order"]] += 1
            waits[summary["wait_slot"]] += 1
            if options.trace:
                print(f"$ {APP} --printer-demo {scenario}")
                print(run.stdout, end="")
            run_label = f" run={attempt}/{options.repeat}" if options.repeat > 1 else ""
            print(f"PASS printer={scenario}{run_label} documents={summary['documents']} pages={summary['pages']} "
                  f"order={summary['order']} wait_slot={summary['wait_slot']} exit=0")
        if options.repeat > 1:
            order_text = " ".join(f"{order}:{n}" for order, n in sorted(orders.items()))
            wait_text = " ".join(f"{w}:{n}" for w, n in sorted(waits.items()))
            print(f"SUMMARY printer={scenario} runs={options.repeat} pass={options.repeat} "
                  f"orders={len(orders)} [{order_text}] wait_slot_counts=[{wait_text}]")
    if options.scenario is None:
        verify_oracle_rejects(full_output)
        verify_errors()


if __name__ == "__main__":
    main()
