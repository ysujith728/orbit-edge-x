"""Read request bodies safely in the small standard-library servers.

Answering and closing while a request body is still arriving can reset the
connection. On Windows the caller may then see "connection aborted" instead of
the real answer, such as 401.
"""

from http.server import BaseHTTPRequestHandler

DISCARD_LIMIT = 1_048_576


def read_body(handler: BaseHTTPRequestHandler, length: int) -> bytes:
    """Read a body whose size the caller has already checked."""
    handler._body_taken = True
    return handler.rfile.read(length)


def discard_body(handler: BaseHTTPRequestHandler) -> None:
    """Throw away a body that a refusal left unread. Oversized bodies are not read."""
    if handler.command != "POST" or getattr(handler, "_body_taken", False):
        return
    handler._body_taken = True
    declared = handler.headers.get("Content-Length", "")
    if not (declared.isascii() and declared.isdecimal()):
        return
    remaining = int(declared)
    if remaining > DISCARD_LIMIT:
        return
    try:
        while remaining > 0:
            chunk = handler.rfile.read(min(remaining, 65_536))
            if not chunk:
                return
            remaining -= len(chunk)
    except OSError:
        return  # The caller has gone; there is nobody left to answer.
