"""Serve the local Harbor results dashboard without emulator dependencies."""

import argparse
import json
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from games.catalog import Catalog

from . import pages
from .results import read_json, read_process_report, read_trial, result_file, trial_page

WEB = Path(__file__).resolve().with_name("static")
ASSETS = {
    **dict.fromkeys(("/", "/tasks", "/leaderboard"), ("index.html", "text/html; charset=utf-8")),
    "/catalog.js": ("catalog.js", "text/javascript; charset=utf-8"),
    "/favicon.ico": ("favicon.ico", "image/x-icon"),
    "/favicon.png": ("favicon.png", "image/png"),
    "/apple-touch-icon.png": ("apple-touch-icon.png", "image/png"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
    "/style.css": ("style.css", "text/css; charset=utf-8"),
}


def byte_range(header, size):
    match = re.fullmatch(r"bytes=(\d*)-(\d*)", header)
    if not match or not size:
        return None
    start, end = match.groups()
    if not start:
        return (max(0, size - int(end)), size - 1) if end and int(end) > 0 else None
    start = int(start)
    end = min(int(end), size - 1) if end else size - 1
    return (start, end) if start <= end else None


class Dashboard(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, host, port, jobs):
        super().__init__((host, port), Handler)
        self.jobs = jobs.resolve()
        self.catalog = Catalog()


class Handler(BaseHTTPRequestHandler):
    def reply(self, data, status=200, mime="application/json", etag=None):
        body = data if isinstance(data, bytes) else json.dumps(data, ensure_ascii=False, allow_nan=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        if etag:
            self.send_header("ETag", etag)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        try:
            self.get()
        except (BrokenPipeError, ConnectionResetError):
            pass

    def do_DELETE(self):
        url = urlsplit(self.path)
        if url.path != "/api/run":
            return self.reply({"error": "not_found"}, status=404)
        port = self.server.server_port
        host = self.headers.get("Host")
        if host not in (f"127.0.0.1:{port}", f"localhost:{port}") or self.headers.get("Origin") != f"http://{host}":
            return self.reply({"error": "local_only"}, status=403)
        query = parse_qs(url.query)
        try:
            archived = pages.archive_run(
                self.server.jobs, query.get("job", [""])[0],
                query.get("trial", [""])[0], self.server.catalog,
            )
        except FileNotFoundError:
            return self.reply({"error": "not_found"}, status=404)
        except OSError:
            return self.reply({"error": "archive_failed"}, status=500)
        if not archived:
            return self.reply({"error": "run_active"}, status=409)
        return self.reply({"ok": True})

    def get(self):
        url = urlsplit(self.path)
        query = {k: values[0] for k, values in parse_qs(url.query).items()}
        if url.path in ASSETS:
            name, mime = ASSETS[url.path]
            return self.reply((WEB / name).read_bytes(), mime=mime)
        if url.path == "/api/runs":
            return self.reply(pages.runs(self.server.jobs, self.server.catalog))
        if url.path == "/api/tasks":
            return self.reply(pages.tasks(self.server.catalog))
        if url.path == "/api/run":
            directory = pages.run_directory(self.server.jobs, query.get("job", ""), query.get("trial", ""))
            if directory is None:
                return self.reply({"error": "Trial not found"}, status=404)
            tag = pages.detail_tag(directory)
            if self.headers.get("If-None-Match") == tag:
                self.send_response(304)
                self.send_header("ETag", tag)
                self.end_headers()
                return
            detail = pages.detail(directory, self.server.catalog)
            if detail is None:
                return self.reply({"error": "Trial not found"}, status=404)
            return self.reply(detail, etag=tag)
        if url.path == "/api/trials":
            try:
                page = max(1, int(query.get("page", 1)))
                size = max(1, min(100, int(query.get("size", 25))))
            except ValueError:
                return self.reply({"error": "Invalid pagination"}, status=400)
            keys = ("job", "game", "case", "stage", "agent", "model", "status")
            filters = {key: query[key] for key in keys if key in query}
            return self.reply(trial_page(self.server.jobs, filters, page, size, self.server.catalog))
        if url.path in ("/api/trial", "/api/replay"):
            result = result_file(self.server.jobs, query.get("job", ""), query.get("id", ""), "result.json")
            trial = read_trial(result.parent, self.server.catalog) if result else None
            if trial is None:
                return self.reply({"error": "Trial not found"}, status=404)
            if url.path == "/api/replay":
                video = result_file(result.parent, "verifier", "replay.mp4") if trial["replay"] else None
                if video is None:
                    return self.reply({"error": "Replay not found"}, status=404)
                return self.video(video)
            trace = read_json(result_file(result.parent, "verifier", "trace.json"), []) if trial["replay"] else []
            trace = trace if isinstance(trace, list) else []
            return self.reply({**trial, "trace": trace, "process": read_process_report(result.parent)})
        self.reply({"error": "Not found"}, status=404)

    def video(self, path):
        try:
            source = path.open("rb")
        except OSError:
            return self.reply({"error": "Replay not available"}, status=404)
        with source:
            size = source.seek(0, 2)
            header = self.headers.get("Range")
            bounds = byte_range(header, size) if header else (0, size - 1)
            if bounds is None:
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{size}")
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            start, end = bounds
            remaining = end - start + 1
            self.send_response(206 if header else 200)
            self.send_header("Content-Type", "video/mp4")
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Content-Length", str(remaining))
            if header:
                self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
            self.end_headers()
            source.seek(start)
            while remaining and (chunk := source.read(min(65536, remaining))):
                self.wfile.write(chunk)
                remaining -= len(chunk)


def main():
    parser = argparse.ArgumentParser(prog="python -m webui", description=__doc__)
    parser.add_argument("--jobs-dir", type=Path, default=Path("jobs"))
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8791)
    args = parser.parse_args()
    with Dashboard(args.host, args.port, args.jobs_dir) as server:
        print(f"http://{args.host}:{server.server_port}/ · Harbor jobs {server.jobs}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
