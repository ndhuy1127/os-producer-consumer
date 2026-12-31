"""Check web/index.html against a saved log, then take the screenshot used in the
report and on the demo slide.

    python docs/tools/capture_web.py      (Windows with Microsoft Edge)

The page is the one `make demo-ui` serves. Its request to run the C program is
answered with results/week8/printer-pool/trace-20-users-5-printers.log, so the
picture shows the run whose numbers the report quotes. Before the screenshot,
the numbers on the page are compared with the log after every single event; the
result goes to results/week8/printer-pool/web-check.json.
"""

import datetime
import hashlib
import json
import os
import sys

from playwright.sync_api import sync_playwright

sys.path.insert(0, os.path.dirname(__file__))
import evidence as ev  # noqa: E402

TRACE = "20-users-5-printers"
PAGE = os.path.join(ev.ROOT, "web", "index.html")
TARGET = os.path.join(os.path.dirname(__file__), "build", "figures", "fig-web-replay.png")
RECORD = os.path.join(ev.POOL, "web-check.json")
ADDRESS = "http://127.0.0.1:8000/"  # answered by serve() below, no server is started


def states(events, slots):
    """What the page must show after each event, worked out from the log alone."""
    count, waiting, printing, finished = 0, set(), set(), []
    for event in events:
        name = event["event"]
        count = event.get("count_after", count)
        if name == "WAIT_SLOT" and event["id"] != "-":
            waiting.add(event["user"])
        elif name == "ENQUEUE":
            waiting.discard(event["user"])
        elif name == "PRINT_START":
            printing.add(event["printer"])
        elif name == "PRINT_DONE":
            printing.discard(event["printer"])
            finished.append(event["id"])
        yield {"n_empty": slots - count, "n_full": count, "n_wait": len(waiting), "n_print": len(printing),
               "finished": len(finished)}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    trace = ev.pool_trace(TRACE)
    with open(os.path.join(ev.POOL, f"trace-{TRACE}.log"), encoding="utf-8") as handle:
        output = handle.read()
    command = ev.pool_summary()["traces"][f"trace-{TRACE}.log"]["command"]
    expected = list(states(trace["events"], trace["config"]["slots"]))
    # A busy moment: queue full, every printer printing, users waiting, a dozen jobs done.
    chosen = next(k for k, state in enumerate(expected, 1)
                  if state["n_empty"] == 0 and state["n_print"] == trace["config"]["printers"]
                  and state["n_wait"] and state["finished"] >= 12)

    def serve(route):
        if "/api/run" in route.request.url:
            route.fulfill(content_type="application/json",
                          body=json.dumps({"command": command, "exit": 0, "output": output}))
        else:
            route.fulfill(path=PAGE, content_type="text/html; charset=utf-8")

    seek = "k => { const bar = document.getElementById('seek'); bar.value = k; bar.dispatchEvent(new Event('input')); }"
    read = ("() => ({...Object.fromEntries(['n_empty', 'n_full', 'n_wait', 'n_print'].map(id =>"
            " [id, Number(document.getElementById(id).textContent)])),"
            " finished: document.querySelectorAll('#finished .job').length})")
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="msedge")
        page = browser.new_page(viewport={"width": 1360, "height": 900}, device_scale_factor=2)
        page.route("**/*", serve)
        page.goto(ADDRESS)
        page.wait_for_function("() => document.getElementById('verdict').textContent.startsWith('PASS')")
        for k, state in enumerate(expected, 1):
            page.evaluate(seek, k)
            shown = page.evaluate(read)
            if shown != state:
                raise SystemExit(f"event {k}: page shows {shown}, log says {state}")
        over = page.locator("#finished .over").count()
        if over != trace["summary"]["overtakes"]:
            raise SystemExit(f"page marks {over} overtaking jobs, log says {trace['summary']['overtakes']}")
        print(f"page matches the log at {len(expected)}/{len(expected)} events, {over} overtaking jobs")
        page.evaluate(seek, chosen)
        os.makedirs(os.path.dirname(TARGET), exist_ok=True)
        page.screenshot(path=TARGET, clip=page.evaluate(
            "() => ({x: 0, y: 0, width: innerWidth, height: Math.ceil("
            "document.querySelector('.lower').getBoundingClientRect().bottom + scrollY) + 12})"), full_page=True)
        print(f"event {chosen}, t = {trace['events'][chosen - 1]['t_ms']} ms: {expected[chosen - 1]}")
        with open(PAGE, "rb") as handle:
            page_hash = hashlib.sha256(handle.read()).hexdigest()
        with open(RECORD, "w", encoding="utf-8", newline="\n") as handle:
            json.dump({"date": datetime.date.today().isoformat(), "browser": f"Microsoft Edge {browser.version}",
                       "page": "web/index.html", "page_sha256": page_hash, "log": f"trace-{TRACE}.log",
                       "events": len(expected), "matching_events": len(expected),
                       "compared": ["ô trống", "lệnh đang chờ", "người đang chờ chỗ", "máy đang in", "số lệnh in xong"],
                       "overtaking_jobs_marked": over, "shown_event": chosen,
                       "shown_t_ms": trace["events"][chosen - 1]["t_ms"], "shown_counts": expected[chosen - 1]},
                      handle, ensure_ascii=False, indent=2)
            handle.write("\n")
        browser.close()


if __name__ == "__main__":
    main()
