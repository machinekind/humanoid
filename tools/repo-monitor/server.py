"""Serve the repository monitor on loopback. Run with `pixi run repo-monitor`."""

import argparse
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import signal
import sys
from tempfile import TemporaryDirectory
from urllib.parse import parse_qs, urlsplit

from history import page
from manifest import root_project
from mirror import Mirror
from model import ReadError
from monitor import Monitor


ROOT = Path(__file__).resolve().parents[2]
STATIC = Path(__file__).with_name("static")
STYLES = ("terminal", "editorial")
TYPES = {".html": "text/html", ".css": "text/css", ".js": "text/javascript",
         ".svg": "image/svg+xml", ".woff2": "font/woff2"}


def assets(style):
    """Map public URLs to the files shipped with the monitor, with the selected style."""
    files = {"/" + path.relative_to(STATIC).as_posix(): path
             for path in STATIC.rglob("*") if path.suffix in TYPES}
    return files | {"/": STATIC / "index.html", "/style.css": STATIC / "styles" / f"{style}.css"}


class Handler(BaseHTTPRequestHandler):
    def reply(self, status, content, mime):
        self.send_response(status)
        self.send_header("Content-Type", mime if mime == "font/woff2" else mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'")
        self.end_headers()
        try:
            self.wfile.write(content)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def data(self, status, body):
        content = json.dumps(body, ensure_ascii=False, default=asdict).encode()
        self.reply(status, content, "application/json")

    def local_request(self):
        # Reject other hosts and origins, which a rebinding DNS name could send.
        host = self.headers.get("Host", "")
        port = self.server.server_port
        origin = self.headers.get("Origin")
        if host not in {f"127.0.0.1:{port}", f"localhost:{port}"} or (origin and origin != "http://" + host):
            self.data(403, {"error": "Use the monitor's local address."})
            return False
        return True

    def do_GET(self):
        if not self.local_request():
            return
        target = urlsplit(self.path)
        query = parse_qs(target.query)
        if target.path in self.server.assets:
            path = self.server.assets[target.path]
            self.reply(200, path.read_bytes(), TYPES[path.suffix])
        elif target.path == "/api/state":
            state = self.server.monitor.state()
            # Polling only needs the refresh status until the snapshot changes.
            if state["snapshot"] and query.get("since") == [state["snapshot"].checked_at]:
                del state["snapshot"]
            self.data(200, state)
        elif target.path == "/api/history":
            self.serve_history(query)
        else:
            self.data(404, {"error": "Resource not found."})

    def serve_history(self, query):
        monitor = self.server.monitor
        try:
            name, range_id = query["repo"][0], query["range"][0]
            version, number = int(query["version"][0]), int(query.get("page", ["0"])[0])
            offsets = {key: int(query[key][0]) for key in ("changes_from", "merge_at") if key in query}
            if len(offsets) > 1 or not all(0 <= n <= 10_000_000 for n in (number, *offsets.values())):
                raise ValueError
            if offsets and range_id not in ("unpinned", "pin-only", "since-manifest"):
                raise ValueError
        except (KeyError, ValueError):
            self.data(400, {"error": "Invalid history request."})
            return
        snapshot = monitor.snapshot_at(version)
        if snapshot is None:
            self.data(409, {"error": "A newer snapshot is available."})
            return
        repo = next((repo for repo in snapshot.repos if repo.name == name), None)
        selected = next((item for item in repo.ranges if item.id == range_id), None) if repo else None
        if selected is None:
            self.data(400, {"error": "Unknown repository or history range."})
            return
        try:
            self.data(200, page(Mirror(monitor.cache, repo.project), selected, number, repo.head, **offsets))
        except ReadError as exc:
            self.data(422, {"error": str(exc)})

    def do_POST(self):
        if not self.local_request():
            return
        if self.path == "/api/refresh":
            self.data(200, self.server.monitor.state(force=True))
        else:
            self.data(404, {"error": "Resource not found."})

    def log_request(self, code="-", size="-"):
        if str(code) != "200":
            super().log_request(code, size)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765, help="local HTTP port (0 selects a free port)")
    parser.add_argument("--style", choices=STYLES, default=STYLES[0], help="interface style")
    args = parser.parse_args()
    root = root_project(ROOT)
    with (TemporaryDirectory(prefix="humanoid-origin-") as directory,
          ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server):
        server.assets = assets(args.style)
        monitor = server.monitor = Monitor(Path(directory), root)
        print(f"http://127.0.0.1:{server.server_port}/", flush=True)
        try:
            monitor.state()
            server.serve_forever()
        except KeyboardInterrupt:
            # Pixi can forward the terminal's interrupt again during cleanup.
            signal.signal(signal.SIGINT, signal.SIG_IGN)
        finally:
            if monitor.worker:
                monitor.worker.join()


if __name__ == "__main__":
    try:
        main()
    except (OSError, ReadError) as error:
        sys.exit(str(error))
