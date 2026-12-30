#!/usr/bin/env python3
"""Serve web/index.html and run bin/producer-consumer for it (`make demo-ui`).

The page only shows what the C program printed. This server has no simulation of
its own: it passes the chosen numbers as command-line arguments and returns the
output unchanged. It listens on 127.0.0.1 only and needs no extra package.
"""

import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
import shlex
import subprocess
import sys
import threading
from urllib.parse import parse_qsl, urlsplit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP = "./bin/producer-consumer"
PAGE = os.path.join(ROOT, "web", "index.html")
OPTIONS = ("users", "printers", "slots", "jobs", "max_pages", "page_ms", "gap_ms", "seed")
MAX_SECONDS = 60
one_run = threading.Lock()  # Runs must not disturb each other's timing.


def estimate_seconds(v):
    """Average length of a run: the slower of the printers and the users' pauses."""
    printing = v["users"] * v["jobs"] * (v["max_pages"] + 1) / 2 * v["page_ms"] / max(v["printers"], 1)
    return (max(printing, v["jobs"] * v["gap_ms"] / 2) + v["max_pages"] * v["page_ms"]) / 1000


def run_program(query):
    """Return (HTTP status, JSON-ready reply). The C program checks the ranges."""
    given = parse_qsl(query, keep_blank_values=True)
    values = dict(given)
    if len(given) != len(OPTIONS) or set(values) != set(OPTIONS):
        return 400, {"error": "Thiếu, thừa hoặc trùng thông số."}
    if not all(text.isascii() and text.isdigit() and len(text) <= 7 for text in values.values()):
        return 400, {"error": "Mỗi thông số phải là số nguyên không âm."}
    numbers = {key: int(text) for key, text in values.items()}
    seconds = estimate_seconds(numbers)
    if seconds > MAX_SECONDS:
        return 400, {"error": f"Cấu hình này chạy khoảng {seconds:.0f} giây, quá giới hạn {MAX_SECONDS} giây. "
                              "Giảm số lệnh, số trang hoặc ms/trang."}
    command = [APP, "--printer-demo", "custom"]
    for key in OPTIONS:
        command += ["--" + key.replace("_", "-"), str(numbers[key])]
    try:
        with one_run:
            result = subprocess.run(command, cwd=ROOT, capture_output=True, encoding="utf-8",
                                    timeout=2 * MAX_SECONDS)
    except FileNotFoundError:
        return 500, {"error": f"Không thấy {APP}. Chạy `make` trước."}
    except subprocess.TimeoutExpired:
        return 500, {"error": "Chương trình C không kết thúc đúng hạn nên đã bị dừng."}
    reply = {"command": shlex.join(command), "exit": result.returncode, "output": result.stdout}
    if result.returncode != 0:
        reply["error"] = f"Chương trình C thoát với mã {result.returncode}: {result.stderr.strip()}"
    return (400 if result.returncode == 2 else 200), reply


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlsplit(self.path)
        if url.path == "/":
            with open(PAGE, "rb") as page:
                self.reply(200, "text/html; charset=utf-8", page.read())
        elif url.path == "/api/run":
            status, body = run_program(url.query)
            self.reply(status, "application/json; charset=utf-8", json.dumps(body, ensure_ascii=False).encode())
        else:
            self.reply(404, "text/plain; charset=utf-8", b"Not found\n")

    def reply(self, status, content_type, body):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        pass


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--port", type=int, default=8000, help="0 picks a free port")
    options = parser.parse_args()
    try:
        server = ThreadingHTTPServer(("127.0.0.1", options.port), Handler)
    except OSError as error:
        sys.exit(f"Không mở được cổng {options.port}: {error.strerror}. "
                 "Thử: python3 scripts/demo_server.py --port 8080")
    print(f"Mở trình duyệt tại http://127.0.0.1:{server.server_port} (Ctrl+C để dừng)", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print()


if __name__ == "__main__":
    main()
