"""Small authenticated search and picture endpoint that runs on every laptop."""

import hmac
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.request import Request, urlopen

from pydantic import ValidationError

from orbit_edge.clips.http import ClipRoutes
from orbit_edge.http_body import discard_body, read_body

from .index import SightingIndex
from .models import SearchQuery, Sighting

MAX_REQUEST = 4_096
MAX_REPLY = 262_144


class OwnPortServer(ThreadingHTTPServer):
    """Windows would otherwise let two programs listen on one port without an error."""

    allow_reuse_address = os.name != "nt"


def create_search_server(
    host: str, port: int, token: str, index: SightingIndex, clips: ClipRoutes | None = None
) -> ThreadingHTTPServer:
    if not token:
        raise ValueError("a nonempty token is required")

    class Handler(BaseHTTPRequestHandler):
        timeout = 5

        def reply(self, status: int, data: dict) -> None:
            discard_body(self)
            body = json.dumps(data).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:
            if clips is None:
                self.reply(404, {"error": "not found"})
                return
            answer = clips.get(self.path)
            try:
                self.send_response(answer.status)
                self.send_header("Content-Type", answer.content_type)
                self.send_header("Content-Length", str(len(answer.body)))
                for name, value in answer.headers.items():
                    self.send_header(name, value)
                self.end_headers()
                self.wfile.write(answer.body)
            except OSError:
                pass  # The viewer closed the picture before it arrived.

        def do_POST(self) -> None:
            supplied = self.headers.get("Authorization", "").encode()
            if not hmac.compare_digest(supplied, f"Bearer {token}".encode()):
                self.reply(401, {"error": "unauthorized"})
                return
            if self.path != "/v1/search":
                self.reply(404, {"error": "not found"})
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 < length <= MAX_REQUEST:
                    raise ValueError("invalid body size")
                query = SearchQuery.model_validate_json(read_body(self, length))
            except (ValueError, ValidationError):
                self.reply(400, {"error": "invalid search"})
                return
            rows = [row.model_dump(mode="json") for row in index.search(query)]
            self.reply(200, {"schema_version": 1, "sightings": rows})

        def log_message(self, format, *args) -> None:
            pass

    return OwnPortServer((host, port), Handler)


def http_fetch(token: str, timeout_s: float = 2.0):
    """Return a fetch function for :func:`orbit_edge.search.ask`."""

    def fetch(endpoint: str, query: SearchQuery) -> list[Sighting]:
        request = Request(
            endpoint.rstrip("/") + "/v1/search",
            data=query.model_dump_json().encode(),
            headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        )
        with urlopen(request, timeout=timeout_s) as response:
            body = response.read(MAX_REPLY + 1)
        if len(body) > MAX_REPLY:
            raise ValueError("search reply is too large")
        return [Sighting.model_validate(row) for row in json.loads(body)["sightings"]]

    return fetch
