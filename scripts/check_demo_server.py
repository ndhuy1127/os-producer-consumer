#!/usr/bin/env python3
"""Check scripts/demo_server.py over HTTP: it returns the C program's own trace."""

import json
import re
import subprocess
import sys
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import urlopen

from check_printer_pool import DEFAULTS, verify_trace


def get(url):
    try:
        with urlopen(url, timeout=30) as response:
            return response.status, response.read().decode("utf-8")
    except HTTPError as error:
        return error.code, error.read().decode("utf-8")


def main():
    server = subprocess.Popen([sys.executable, "scripts/demo_server.py", "--port", "0"],
                              stdout=subprocess.PIPE, encoding="utf-8")
    try:
        base = re.search(r"http://127\.0\.0\.1:\d+", server.stdout.readline()).group()
        status, page = get(base + "/")
        assert status == 200 and page.startswith("<!DOCTYPE html>"), (status, page[:80])
        assert not re.search(r"""(src|href)=["']?(https?:)?//""", page), "page must work offline"

        settings = dict(DEFAULTS, users=6, printers=3, slots=2, page_ms=5, seed=7)
        status, body = get(base + "/api/run?" + urlencode(settings))
        reply = json.loads(body)
        assert status == 200 and reply["exit"] == 0 and "error" not in reply, reply
        verify_trace(settings, reply["output"])
        assert reply["command"].startswith("./bin/producer-consumer --printer-demo custom --users 6 "), reply

        rejected = {
            "users=0": dict(settings, users=0), "users=65": dict(settings, users=65),
            "negative": dict(settings, users=-1), "text": dict(settings, users="2;ls"),
            "unknown": dict(settings, extra=1), "missing": {"users": 2},
            "too-long": dict(settings, users=64, printers=1, jobs=50, page_ms=1000),
        }
        for name, bad in rejected.items():
            status, body = get(base + "/api/run?" + urlencode(bad))
            assert status == 400 and json.loads(body)["error"], (name, status, body)
        for path in ("/../Makefile", "/src/main.c", "/api"):
            assert get(base + path)[0] == 404, path
    finally:
        server.terminate()
        server.wait(timeout=10)
    print(f"Server tests PASS: page=1 run=1 rejected={len(rejected)} not_found=3")


if __name__ == "__main__":
    main()
