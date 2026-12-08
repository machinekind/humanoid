"""Serve the origin monitor on loopback. Run with `pixi run repo-monitor`."""

import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from urllib.parse import parse_qs, urlsplit

from errors import ReadError
from monitor import Monitor
from origins import history, root_project


STATIC = Path(__file__).with_name("static")
# Keys are public URLs. Serve only the assets shipped with the monitor.
ASSETS = {
    "/": ("index.html", "text/html"),
    "/style.css": ("style.css", "text/css"),
    "/views.css": ("views.css", "text/css"),
    "/icon.svg": ("icon.svg", "image/svg+xml"),
}
for module in ("app", "ui", "repositories", "history", "graph", "pulls"):
    asset = f"{module}.js"
    ASSETS["/" + asset] = (asset, "text/javascript")


class Handler(BaseHTTPRequestHandler):
    def reply(self, status, content, mime):
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; font-src 'self' https://cdn.jsdelivr.net; "
                         "object-src 'none'; base-uri 'none'; frame-ancestors 'none'")
        self.end_headers()
        try:
            self.wfile.write(content)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def data(self, status, body):
        self.reply(status, json.dumps(body, ensure_ascii=False).encode(), "application/json")

    def local_request(self):
        host = self.headers.get("Host", "")
        port = self.server.server_port
        origin = self.headers.get("Origin")
        if host not in {f"127.0.0.1:{port}", f"localhost:{port}"} or (
            origin and origin != "http://" + host
        ):
            self.data(403, {"error": "Use the monitor's local address."})
            return False
        return True

    def do_GET(self):
        if not self.local_request():
            return
        target = urlsplit(self.path)
        if target.path in ASSETS:
            filename, mime = ASSETS[target.path]
            self.reply(200, (STATIC / filename).read_bytes(), mime)
        elif target.path == "/api/state":
            self.data(200, self.server.monitor.state())
        elif target.path == "/api/history":
            self.serve_history(parse_qs(target.query))
        else:
            self.data(404, {"error": "Resource not found."})

    def serve_history(self, query):
        monitor = self.server.monitor
        try:
            name = query["repo"][0]
            version = int(query["version"][0])
            page = int(query.get("page", ["0"])[0])
            if not 0 <= page <= 10_000_000:
                raise ValueError
            snapshot = monitor.snapshot_at(version)
            if snapshot is None:
                self.data(409, {"error": "A newer snapshot is available."})
                return
            repo = next(repo for repo in snapshot["repos"] if repo["name"] == name)
        except (KeyError, ValueError, StopIteration):
            self.data(400, {"error": "Unknown repository or invalid history page."})
            return
        try:
            self.data(200, history(monitor.cache, repo, query.get("scope", ["head"])[0], page))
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
    parser.add_argument("--port", type=int, default=8765, help="Local HTTP port (0 selects a free port)")
    args = parser.parse_args()
    root = root_project()
    with TemporaryDirectory(prefix="humanoid-origin-") as directory:
        with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
            monitor = server.monitor = Monitor(Path(directory), root)
            print(f"http://127.0.0.1:{server.server_port}/", flush=True)
            monitor.state()
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass
            finally:
                if monitor.worker:
                    monitor.worker.join()


if __name__ == "__main__":
    try:
        main()
    except (OSError, ReadError) as error:
        sys.exit(str(error))
