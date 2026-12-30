"""Read the evidence logs so slides and report quote the same numbers.

Every number shown on a slide or in the report that describes a run comes from
results/week7 or, for several printers, results/week8/printer-pool through these
helpers; nothing here invents data.
"""

import json
import os
import re

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
WEEK7 = os.path.join(ROOT, "results", "week7")
POOL = os.path.join(ROOT, "results", "week8", "printer-pool")
POOL_TRACES = ("20-users-5-printers", "20-users-1-printer", "2-users-5-printers")

JOBS = {
    "J01": ("A", "BaoCao.pdf", 8),
    "J02": ("B", "DeCuong.pdf", 2),
    "J03": ("C", "BaiTap.pdf", 3),
    "J04": ("A", "PhuLuc.pdf", 1),
}
LABELS = {
    "WAIT_SLOT": "CHỜ CHỖ TRỐNG", "WAIT_ITEM": "MÁY CHỜ LỆNH", "ENQUEUE": "ĐÃ GỬI",
    "DEQUEUE": "ĐÃ LẤY LỆNH", "PRINT_START": "BẮT ĐẦU IN", "PRINT_DONE": "IN XONG",
    "STOP_ENQUEUE": "GỬI STOP", "STOP_DEQUEUE": "NHẬN STOP",
}


def read(name):
    with open(os.path.join(WEEK7, name), encoding="utf-8") as handle:
        return handle.read()


def summary():
    return json.loads(read("test-summary.json"))


def traces():
    """Return {scenario: (raw_lines, events, summary_line)} from printer-traces.log."""
    result, current, lines = {}, None, []
    for line in read("printer-traces.log").splitlines():
        match = re.match(r"\$ \./bin/producer-consumer --printer-demo (\w+)", line)
        if match:
            current, lines = match.group(1), []
            continue
        if current is None:
            continue
        if line.startswith("t_ms="):
            lines.append(line)
        elif line.startswith("printer: "):
            events = [parse_event(raw) for raw in lines]
            result[current] = (list(lines), events, line)
            current = None
    return result


def parse_event(line):
    metadata, label = line.split(" | ", 1)
    fields = dict(word.split("=", 1) for word in metadata.split())
    fields["label"] = label
    for key in ("t_ms", "event_seq", "op_seq", "enqueue_seq", "count_after", "capacity"):
        if key in fields:
            fields[key] = int(fields[key])
    return fields


def semaphore_table(events, capacity=2):
    """Derive empty/full after each queue operation and its matching post.

    The program never reads semaphore values (no sem_getvalue). These values
    follow from count_after and the wait/post rule; a sender blocked on empty
    takes the slot released by the printer at once.
    """
    rows, waiting_slot = [], 0
    for event in events:
        name = event["event"]
        if name == "WAIT_SLOT":
            waiting_slot += 1
        if "count_after" not in event and name != "WAIT_SLOT":
            continue
        count = event.get("count_after")
        if count is None:
            rows.append((event, None, 0, None))
            continue
        empty, full = capacity - count, count
        if name in ("DEQUEUE", "STOP_DEQUEUE") and waiting_slot:
            empty -= 1  # The released permit goes straight to the waiting sender.
            waiting_slot -= 1
        rows.append((event, count, empty, full))
    return rows


def free_distribution():
    """Return (runs, [(order, count)], wait_counts) for the free scenario."""
    text = read("printer-stress.log")
    match = re.search(r"SUMMARY printer=free runs=(\d+) pass=(\d+) orders=\d+ \[([^\]]*)\] "
                      r"wait_slot_counts=\[([^\]]*)\]", text)
    runs, passed = int(match.group(1)), int(match.group(2))
    orders = []
    for item in match.group(3).split():
        order, count = item.rsplit(":", 1)
        orders.append((order.split(","), int(count)))
    orders.sort(key=lambda pair: -pair[1])
    waits = [tuple(map(int, item.split(":"))) for item in match.group(4).split()]
    return runs, passed, orders, waits


def scenario_summary(name):
    text = read("printer-stress.log")
    match = re.search(rf"SUMMARY printer={name} runs=(\d+) pass=(\d+)", text)
    return int(match.group(1)), int(match.group(2))


def stress_rows():
    rows = []
    for line in read("stress.log").splitlines():
        if line.startswith("| ") and not line.startswith("| Cấu hình") and not line.startswith("| ---"):
            cells = [cell.strip() for cell in line.strip("|").split("|")]
            rows.append(cells)
    return rows


def environment():
    return dict(line.split("=", 1) for line in read("environment.log").splitlines() if "=" in line)


def pool_summary():
    """The run recorded by scripts/validate_pool.py; stop if it did not pass."""
    with open(os.path.join(POOL, "summary.json"), encoding="utf-8") as handle:
        run = json.load(handle)
    if run["failures"] or run["build_warnings"]:
        raise SystemExit("results/week8/printer-pool did not pass")
    return run


def pool_trace(name):
    """Return {config, events, summary} of one saved --printer-demo custom log."""
    with open(os.path.join(POOL, f"trace-{name}.log"), encoding="utf-8") as handle:
        lines = handle.read().splitlines()
    def numbers(prefix):
        words = next(line for line in lines if line.startswith(prefix)).split()[1:]
        fields = dict(word.split("=", 1) for word in words)
        return {key: int(value) if value.isdigit() else value for key, value in fields.items()}
    trace = {"config": numbers("config: "), "summary": numbers("pool: "),
             "events": [parse_event(line) for line in lines if line.startswith("t_ms=")]}
    # The figures mark these jobs, so they must be the ones the C program counted.
    if len(overtaking_jobs(trace["events"])) != trace["summary"]["overtakes"]:
        raise SystemExit(f"overtakes in trace-{name}.log do not match its summary line")
    return trace


def overtaking_jobs(events):
    """Jobs finished while a job that entered the queue earlier was not."""
    pending, found = {}, set()
    for event in events:
        if event["event"] == "ENQUEUE":
            pending[event["id"]] = event["enqueue_seq"]
        elif event["event"] == "PRINT_DONE":
            rank = pending.pop(event["id"])
            if any(earlier < rank for earlier in pending.values()):
                found.add(event["id"])
    return found


def queue_shares(trace):
    """Percent of the run (1 ms resolution) with the queue full and empty."""
    slots, end = trace["config"]["slots"], trace["events"][-1]["t_ms"]
    steps = [(0, 0)] + [(e["t_ms"], e["count_after"]) for e in trace["events"] if "count_after" in e] + [(end, 0)]
    spent = {0: 0, slots: 0}
    for (begin, count), (after, _) in zip(steps, steps[1:]):
        if count in spent:
            spent[count] += after - begin
    return round(100 * spent[slots] / end), round(100 * spent[0] / end)


def slot_waits(events):
    """(waits by users, waits by main while sending STOP)."""
    ids = [event["id"] for event in events if event["event"] == "WAIT_SLOT"]
    return len(ids) - ids.count("-"), ids.count("-")


def waiting_users(events):
    """[(t_ms, users blocked on `empty`)] after each event that changes it."""
    waiting, series = set(), [(0, 0)]
    for event in events:
        if event["event"] == "WAIT_SLOT":
            waiting.add(event["id"])
        elif event["event"] == "ENQUEUE" and event["id"] in waiting:
            waiting.discard(event["id"])
        else:
            continue
        series.append((event["t_ms"], len(waiting - {"-"})))  # "-" is main sending STOP
    return series


if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    full = traces()["full"][1]
    for row in semaphore_table(full):
        print(row[0]["t_ms"], row[0]["event"], row[0]["id"], row[1:])
    print(free_distribution())
    print(stress_rows()[:2])
    print(summary()["sanitizers"], environment()["commit"])
    for item in POOL_TRACES:
        trace = pool_trace(item)
        print(item, trace["summary"], queue_shares(trace), slot_waits(trace["events"]),
              max(count for _, count in waiting_users(trace["events"])))
