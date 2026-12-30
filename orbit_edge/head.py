"""Small authenticated HTTP event collector for the Review 1 testbed."""

from collections import OrderedDict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import hmac
import json
from threading import Lock

from .contracts import DetectionEvent
from .http_body import discard_body, read_body

MAX_BODY = 8192
MAX_EVENTS = 1000


class EventStore:
    def __init__(self):
        self.events = OrderedDict()
        self.lock = Lock()

    def add(self, event: DetectionEvent) -> bool:
        with self.lock:
            if event.event_id in self.events:
                if self.events[event.event_id] != event:
                    raise ValueError("event ID reused with different content")
                return False
            self.events[event.event_id] = event
            if len(self.events) > MAX_EVENTS:
                self.events.popitem(last=False)
            return True

    def snapshot(self) -> dict:
        with self.lock:
            return {
                "retained_event_count": len(self.events),
                "nodes": sorted({event.node_id for event in self.events.values()}),
                "events": [event.to_dict() for event in self.events.values()],
            }


def create_server(host: str, port: int, token: str) -> ThreadingHTTPServer:
    if not token:
        raise ValueError("a nonempty token is required")
    store = EventStore()

    class Handler(BaseHTTPRequestHandler):
        timeout = 5

        def reply(self, status: int, data: dict):
            discard_body(self)
            encoded = json.dumps(data).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(encoded)))
            self.end_headers()
            self.wfile.write(encoded)

        def authorized(self) -> bool:
            supplied = self.headers.get("Authorization", "").encode("utf-8")
            expected = f"Bearer {token}".encode("utf-8")
            if hmac.compare_digest(supplied, expected):
                return True
            self.reply(401, {"error": "unauthorized"})
            return False

        def do_GET(self):
            if self.path == "/health":
                self.reply(200, {"status": "ok", "mode": "review-prototype"})
            elif self.path == "/snapshot":
                if self.authorized():
                    self.reply(200, store.snapshot())
            else:
                self.reply(404, {"error": "not found"})

        def do_POST(self):
            if self.path != "/events":
                self.reply(404, {"error": "not found"})
                return
            if not self.authorized():
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 < length <= MAX_BODY:
                    self.reply(413, {"error": "invalid body size"})
                    return
                event = DetectionEvent.parse(json.loads(read_body(self, length)))
                inserted = store.add(event)
            except (ValueError, UnicodeError):
                self.reply(400, {"error": "invalid event"})
                return
            self.reply(201 if inserted else 200, {"accepted": True,
                                                  "duplicate": not inserted})

        def log_message(self, format, *args):
            pass

    return ThreadingHTTPServer((host, port), Handler)

