"""Serve a still image or clip as MJPEG so the phone path can be tested without a phone."""

from __future__ import annotations

import time
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BOUNDARY = "orbitframe"


def create_fake_phone(
    next_jpeg: Callable[[], bytes], *, host: str = "127.0.0.1", port: int = 0, fps: float = 10
) -> ThreadingHTTPServer:
    """Return a server whose ``/video`` path behaves like an IP camera app."""
    if fps <= 0:
        raise ValueError("fps must be positive")

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            if self.path != "/video":
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header(
                "Content-Type", f"multipart/x-mixed-replace; boundary={BOUNDARY}"
            )
            self.end_headers()
            try:
                while not getattr(self.server, "stopping", False):
                    body = next_jpeg()
                    self.wfile.write(
                        f"--{BOUNDARY}\r\nContent-Type: image/jpeg\r\n"
                        f"Content-Length: {len(body)}\r\n\r\n".encode()
                        + body
                        + b"\r\n"
                    )
                    time.sleep(1 / fps)
            except OSError:
                return

        def log_message(self, format, *args) -> None:
            pass

    server = ThreadingHTTPServer((host, port), Handler)
    server.daemon_threads = True
    return server
