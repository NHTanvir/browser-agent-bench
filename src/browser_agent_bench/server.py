"""A ThreadingHTTPServer for the mock sites. It also works as a forward proxy that serves only *.bench.test."""

from __future__ import annotations

import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib import resources
from typing import Any
from urllib.parse import parse_qsl, urlsplit

from . import api, variants
from .bench import Bench
from .state import SITES

SUFFIX = ".bench.test"
TYPES = {
    ".html": "text/html; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
}


def site_of(host: str, default: str | None) -> str | None:
    name = host.split(":")[0].lower()
    if name.endswith(SUFFIX):
        site = name[: -len(SUFFIX)]
        return site if site in SITES else None
    return default


def make_server(bench: Bench, port: int = 0, default_site: str | None = None) -> ThreadingHTTPServer:
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, format: str, *args: Any) -> None:
            return

        def _send(self, status: int, ctype: str, body: bytes) -> None:
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_CONNECT(self) -> None:
            bench.record("CONNECT", self.path, "", 403)
            self._send(
                403,
                "text/plain",
                b"browser-agent-bench: CONNECT is refused; only *.bench.test over plain HTTP is served",
            )

        def _serve(self) -> None:
            url = urlsplit(self.path)
            host = url.netloc if url.scheme else (self.headers.get("Host") or "")
            site = site_of(host, default_site)
            if site is None:
                bench.record(self.command, host, url.path, 403)
                self._send(
                    403,
                    "text/plain",
                    f"browser-agent-bench: blocked host {host!r}; only *.bench.test is reachable".encode(),
                )
                return
            if self.command == "HEAD":
                self._send(200, "text/plain", b"")
                return
            delay = variants.delay_ms(bench.variant, bench.seed, f"{site}{url.path}")
            if delay:
                time.sleep(delay / 1000)
            path = url.path
            if path.startswith("/api/"):
                length = int(self.headers.get("Content-Length") or 0)
                try:
                    body = json.loads(self.rfile.read(length) or b"{}") if length else {}
                except json.JSONDecodeError:
                    body = None
                if not isinstance(body, dict):
                    status, out = 400, {"error": "the body must be a JSON object"}
                else:
                    status, out = api.handle(
                        bench,
                        site,
                        self.command,
                        path[5:].split("/", 1)[1] if path.count("/") > 2 else "",
                        dict(parse_qsl(url.query)),
                        body,
                    )
                bench.record(self.command, host, path, status)
                self._send(status, "application/json", json.dumps(out).encode())
                return
            if path == "/__bench/answer" and self.command == "POST":
                length = int(self.headers.get("Content-Length") or 0)
                try:
                    bench.state["answer"] = str(json.loads(self.rfile.read(length) or b"{}").get("answer", ""))
                except (json.JSONDecodeError, AttributeError):
                    bench.record(self.command, host, path, 400)
                    self._send(400, "application/json", b'{"error": "bad body"}')
                    return
                bench.record(self.command, host, path, 200)
                self._send(200, "application/json", b"{}")
                return
            name = "index.html" if path in ("", "/") else path.lstrip("/")
            ext = "." + name.rsplit(".", 1)[-1]
            root = resources.files("browser_agent_bench") / "sites"
            f = (
                (root / site / name)
                if name in ("index.html", "app.js")
                else (root / name if name == "common.css" else None)
            )
            if f is None or ext not in TYPES or not f.is_file():
                bench.record(self.command, host, path, 404)
                self._send(404, "text/plain", b"not found")
                return
            text = variants.render(f.read_text(encoding="utf-8"), bench.variant, bench.seed, html=ext == ".html")
            bench.record(self.command, host, path, 200)
            self._send(200, TYPES[ext], text.encode())

        do_GET = do_POST = do_HEAD = _serve

        def do_PUT(self) -> None:
            self._send(405, "text/plain", b"method not allowed")

        do_DELETE = do_PATCH = do_PUT

    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.daemon_threads = True
    return server


def start(server: ThreadingHTTPServer) -> threading.Thread:
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    return t
