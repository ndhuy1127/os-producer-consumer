#!/usr/bin/env python3
"""Check `--printer-demo custom`: replay its trace with an independent oracle.

The queue must be FIFO at DEQUEUE. With several printers the completion order may
differ, so printing is checked per printer: one job at a time, long enough for its
page count, and exactly one STOP after its last job.
"""

import argparse
from collections import Counter, deque
import os
import shlex
import subprocess

from check_printer_demo import APP, EVENT_LABELS, HOOK, execute, fields, find_line, set_fields

DEFAULTS = dict(users=20, printers=5, slots=4, jobs=2, max_pages=5, page_ms=50, gap_ms=0, seed=1)
# name: (settings that differ from DEFAULTS, facts that must hold in the summary)
CASES = {
    "20-users-5-printers": (dict(page_ms=20), lambda s: s["max_printing"] == 5 and s["wait_slot"] > 0),
    "one-printer": (dict(printers=1, slots=2, page_ms=5),
                    lambda s: s["max_printing"] == 1 and s["overtakes"] == 0 and s["wait_slot"] > 0),
    "few-users": (dict(users=2, slots=8, jobs=4, page_ms=10, gap_ms=60), lambda s: s["wait_item"] > 0),
    "one-slot": (dict(users=8, printers=3, slots=1, jobs=5, page_ms=2), lambda s: s["max_count"] == 1),
    "more-printers-than-jobs": (dict(users=1, printers=8, page_ms=5), lambda s: s["wait_item"] > 0),
    "single-job": (dict(users=1, printers=1, slots=1, jobs=1, max_pages=1, page_ms=0),
                   lambda s: s["documents"] == 1),
    "limits": (dict(users=64, printers=64, slots=16, jobs=50, page_ms=0), lambda s: s["documents"] == 3200),
}


def arguments(settings):
    result = ["--printer-demo", "custom"]
    for key, value in settings.items():
        result += ["--" + key.replace("_", "-"), str(value)]
    return result


def verify_trace(settings, output):
    config = dict(DEFAULTS, **settings)
    users, printers, slots = config["users"], config["printers"], config["slots"]
    lines = output.splitlines()
    assert lines[0].startswith("config: ") and lines[-1].startswith("pool: "), (lines[0], lines[-1])
    assert fields(lines[0].removeprefix("config: ")) == {k: str(v) for k, v in config.items()}, lines[0]

    queue, queued, taken = deque(), [], []
    page_counts, submitted = {}, Counter()
    printing = {}                       # printer -> [job, start time or None]
    stopped, finished = [], []
    totals = {m: [0, 0, 0] for m in range(1, printers + 1)}
    facts = Counter(max_count=0, max_printing=0, wait_slot=0, wait_item=0, overtakes=0)
    last_op = stops_queued = 0
    for index, line in enumerate(lines[1:-2], 1):
        metadata, label = line.split(" | ", 1)
        event = fields(metadata)
        name, job = event["event"], event["id"]
        time = int(event["t_ms"])
        assert label == EVENT_LABELS.get(name) and int(event["event_seq"]) == index and time >= 0, line
        if job == "-":
            assert event["user"] == event["pages"] == "-", line
        else:
            number = int(job.removeprefix("J")) - 1
            assert job == f"J{number + 1:03d}" and 0 <= number < users * config["jobs"], line
            assert event["user"] == f"U{number // config['jobs'] + 1:02d}", line
            pages = int(event["pages"])
            assert 1 <= pages <= config["max_pages"], line
            assert page_counts.setdefault(job, pages) == pages, line
        by_printer = name in ("WAIT_ITEM", "DEQUEUE", "PRINT_START", "PRINT_DONE", "STOP_DEQUEUE")
        assert by_printer == (event["printer"] != "-"), line
        printer = int(event["printer"].removeprefix("M")) if by_printer else None
        assert printer is None or (printer in totals and printer not in stopped), line

        if name in ("ENQUEUE", "STOP_ENQUEUE", "DEQUEUE", "STOP_DEQUEUE"):
            assert (job == "-") == name.startswith("STOP_"), line
            if name.endswith("ENQUEUE"):
                sequence = len(queued) + stops_queued + 1
                queue.append((job, sequence))
                if job == "-":
                    assert len(queued) == users * config["jobs"], line   # STOP follows all DATA
                    stops_queued += 1
                else:
                    assert not stops_queued and number % config["jobs"] == submitted[event["user"]], line
                    submitted[event["user"]] += 1
                    queued.append(job)
            else:
                assert queue and printer not in printing, line
                expected, sequence = queue.popleft()
                assert expected == job, (expected, line)                 # FIFO
                if job == "-":
                    stopped.append(printer)
                    totals[printer][2] += 1
                else:
                    taken.append(job)
                    printing[printer] = [job, None]
            last_op += 1
            assert int(event["op_seq"]) == last_op and int(event["enqueue_seq"]) == sequence, line
            assert int(event["capacity"]) == slots and int(event["count_after"]) == len(queue) <= slots, line
            facts["max_count"] = max(facts["max_count"], len(queue))
        elif name == "PRINT_START":
            assert printing.get(printer) == [job, None], line
            printing[printer][1] = time
            busy = sum(start is not None for _, start in printing.values())
            facts["max_printing"] = max(facts["max_printing"], busy)
        elif name == "PRINT_DONE":
            held, start = printing.pop(printer, (None, None))
            assert held == job and start is not None, line
            assert time - start >= config["page_ms"] * pages, line
            finished.append(job)
            totals[printer][0] += 1
            totals[printer][1] += pages
        elif name == "WAIT_ITEM":
            assert job == "-" and printer not in printing, line
            facts["wait_item"] += 1
        else:
            assert name == "WAIT_SLOT", line
            facts["wait_slot"] += 1

    assert taken == queued and sorted(finished) == sorted(queued), (queued, taken, finished)
    assert len(set(queued)) == len(queued) == users * config["jobs"], queued
    assert not queue and not printing and sorted(stopped) == list(totals), (queue, printing, stopped)
    position = {job: i for i, job in enumerate(queued)}
    pending = set(range(len(queued)))
    for job in finished:
        facts["overtakes"] += position[job] != min(pending)
        pending.remove(position[job])

    prefix = "printers(documents/pages/STOP): "
    assert lines[-2] == prefix + " ".join(f"M{m}={d}/{p}/{s}" for m, (d, p, s) in totals.items()), lines[-2]
    summary = fields(lines[-1].removeprefix("pool: "))
    workers = f"{users}P/{printers}C"
    expected = dict(documents=len(queued), pages=sum(page_counts.values()), final_count=0,
                    stop_dequeued=printers, created=workers, joined=workers, **facts,
                    verification="PASS", run_status=0)
    assert summary == {key: str(value) for key, value in expected.items()}, (summary, expected)
    return expected, page_counts, finished


def verify_oracle_rejects():
    """Corrupt a real trace and require every corrupted copy to be rejected."""
    settings = dict(users=4, printers=2, slots=2, jobs=2, page_ms=10)
    original = execute(APP, arguments(settings)).stdout.splitlines()
    verify_trace(settings, "\n".join(original))
    data = [fields(line.split(" | ")[0]) for line in original[1:-2]]
    taken = [e for e in data if e["event"] == "DEQUEUE"]

    def swap_jobs(lines, event, first, second):
        a, b = find_line(lines, event, first["id"]), find_line(lines, event, second["id"])
        for index, job in ((a, second), (b, first)):
            lines[index] = set_fields(lines[index], id=job["id"], user=job["user"], pages=job["pages"])

    def fifo_swap(lines):
        swap_jobs(lines, "DEQUEUE", taken[0], taken[1])

    def over_capacity(lines):
        index = find_line(lines, "ENQUEUE", taken[0]["id"])
        lines[index] = set_fields(lines[index], count_after="3")

    def wrong_printer(lines):
        index = find_line(lines, "PRINT_DONE", taken[0]["id"])
        lines[index] = set_fields(lines[index], printer="M2" if taken[0]["printer"] == "M1" else "M1")

    def wrong_user(lines):
        index = find_line(lines, "ENQUEUE", taken[0]["id"])
        lines[index] = set_fields(lines[index], user="U04" if taken[0]["user"] != "U04" else "U03")

    def short_print(lines):
        start = data[find_line(lines, "PRINT_START", taken[-1]["id"]) - 1]
        index = find_line(lines, "PRINT_DONE", taken[-1]["id"])
        lines[index] = set_fields(lines[index], t_ms=start["t_ms"])

    def lost_job(lines):
        lines.pop(find_line(lines, "PRINT_DONE", taken[-1]["id"]))

    def two_stops_one_printer(lines):
        indexes = [i for i, line in enumerate(lines) if " event=STOP_DEQUEUE " in line]
        assert len(indexes) == 2, indexes
        first = fields(lines[indexes[0]].split(" | ")[0])["printer"]
        lines[indexes[1]] = set_fields(lines[indexes[1]], printer=first)

    def summary_overtakes(lines):
        words = lines[-1].split(" ")
        lines[-1] = " ".join("overtakes=999" if w.startswith("overtakes=") else w for w in words)

    mutations = (fifo_swap, over_capacity, wrong_printer, wrong_user, short_print, lost_job,
                 two_stops_one_printer, summary_overtakes)
    for mutation in mutations:
        lines = list(original)
        mutation(lines)
        assert lines != original, mutation.__name__
        try:
            verify_trace(settings, "\n".join(lines))
        except AssertionError:
            print(f"PASS pool-oracle-rejects={mutation.__name__}")
            continue
        raise AssertionError(f"oracle accepted corrupted trace: {mutation.__name__}")
    return len(mutations)


def verify_errors():
    base = ["--printer-demo", "custom"]
    limits = {"--users": (1, 64), "--printers": (1, 64), "--slots": (1, 1024), "--jobs": (1, 50),
              "--max-pages": (1, 50), "--page-ms": (0, 1000), "--gap-ms": (0, 5000), "--seed": (0, 1000000)}
    invalid = [[*base, option, str(high + 1)] for option, (_, high) in limits.items()]
    invalid += [[*base, option, "0"] for option, (low, _) in limits.items() if low == 1]
    invalid += [[*base, "--users"], [*base, "--users", "--printers", "2"], [*base, "--users", "-1"],
                [*base, "--users", "3x"], [*base, "--users", ""], [*base, "--users", "2", "--users", "2"],
                [*base, "--capacity", "2"], [*base, "--quiet"], [*base, "extra"],
                ["--users", "2"], ["--printers", "2", *base], ["--printer-demo", "full", "--users", "2"]]
    for args in invalid:
        for binary in (APP, HOOK):
            run = execute(binary, args, expected=2, mode="forbid")
            assert not run.stdout and run.stderr.startswith("CLI:"), (args, run)
    assert "--printer-demo custom [--users U]" in execute(HOOK, ["--help"], mode="forbid").stdout

    # Threads are created in the order M1, M2, U01, U02, U03; fail each one in turn.
    small = arguments(dict(users=3, printers=2, page_ms=1))
    for failing in range(1, 6):
        run = execute(HOOK, small, expected=1, mode=f"printer-create-{failing}")
        assert "pthread_create" in run.stderr, run.stderr
        summary = fields(run.stdout.splitlines()[-1].removeprefix("pool: "))
        printers, users = min(failing - 1, 2), max(0, failing - 3)
        workers = f"{users}P/{printers}C"
        assert summary["created"] == summary["joined"] == workers, summary
        assert summary["final_count"] == "0" and summary["stop_dequeued"] == str(printers), summary
        assert summary["verification"] == "FAIL" and summary["run_status"] == "1", summary
        print(f"PASS pool-create-{failing} joined={workers} exit=1")

    with open("/dev/full", "wb") as output:
        run = subprocess.run([APP, *small], stdout=output, stderr=subprocess.PIPE, encoding="utf-8", timeout=10)
    assert run.returncode == 1 and run.stderr.startswith("printer pool: log output failed:"), run
    print(f"Pool errors PASS: invalid={len(invalid)} (production+hook), create_errors=5, output_errors=1")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--case", choices=CASES, action="append", help="Run only the selected cases")
    parser.add_argument("--repeat", type=int, default=1)
    parser.add_argument("--app", default=APP, help="Command to run instead of the normal binary, e.g. a sanitizer build")
    options = parser.parse_args()
    assert options.repeat >= 1, "--repeat must be positive"
    command = shlex.split(options.app)
    for name in options.case or CASES:
        settings, expected_facts = CASES[name]
        plans, orders, overtakes = [], set(), []
        for _ in range(options.repeat):
            run = subprocess.run([*command, *arguments(settings)], capture_output=True, text=True,
                                 encoding="utf-8", timeout=60)
            assert run.returncode == 0 and not run.stderr, (name, run.returncode, run.stderr)
            summary, pages, finished = verify_trace(settings, run.stdout)
            assert expected_facts(summary), (name, summary)
            plans.append(pages)
            orders.add(tuple(finished))
            overtakes.append(summary["overtakes"])
        assert all(plan == plans[0] for plan in plans), f"{name}: same seed gave different page counts"
        print(f"PASS pool={name} runs={options.repeat} documents={summary['documents']} pages={summary['pages']} "
              f"max_count={summary['max_count']} max_printing={summary['max_printing']} "
              f"wait_slot={summary['wait_slot']} wait_item={summary['wait_item']} "
              f"overtakes={min(overtakes)}..{max(overtakes)} finish_orders={len(orders)}")
    if options.case is None and options.app == APP:
        rejected = verify_oracle_rejects()
        verify_errors()
        print(f"Pool tests PASS: cases={len(CASES)} oracle_rejects={rejected}")


if __name__ == "__main__":
    main()
