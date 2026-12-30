"""Standalone HTTP adapter for CORE-01; the Review prototype remains separate."""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from urllib.parse import parse_qs, unquote, urlsplit

from pydantic import ValidationError

from orbit_edge.http_body import discard_body, read_body

from .models import Heartbeat, NodeRegistration, SessionRequest
from .registry import (
    AuthenticationError,
    CapacityError,
    ClusterRegistry,
    ConflictError,
    EventGapError,
)

MAX_BODY = 32_768


class PayloadTooLarge(ValueError):
    pass


def create_server(host: str, port: int, registry: ClusterRegistry) -> ThreadingHTTPServer:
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

        def bearer(self) -> str:
            header = self.headers.get("Authorization", "")
            scheme, separator, token = header.partition(" ")
            return token if separator and scheme.lower() == "bearer" else ""

        def read_json(self) -> dict:
            lengths = self.headers.get_all("Content-Length", [])
            if (
                self.headers.get("Transfer-Encoding")
                or len(lengths) != 1
                or not lengths[0].isascii()
                or not lengths[0].isdecimal()
            ):
                raise ValueError("invalid body size")
            length = int(lengths[0])
            if length > MAX_BODY:
                raise PayloadTooLarge("membership request exceeds size limit")
            if length <= 0:
                raise ValueError("invalid body size")
            body = read_body(self, length)
            if len(body) != length:
                raise ValueError("incomplete request body")
            return json.loads(body)

        def do_GET(self):
            try:
                url = urlsplit(self.path)
            except ValueError:
                self.reply(400, {"error": "invalid request path"})
                return
            if url.path == "/health":
                self.reply(200, {"status": "ok", "component": "cluster-membership"})
                return
            if url.path not in {"/v1/snapshot", "/v1/membership/events"}:
                self.reply(404, {"error": "not found"})
                return
            try:
                registry.authorize_join(self.bearer())
                if url.path == "/v1/snapshot":
                    self.reply(200, registry.snapshot())
                else:
                    values = parse_qs(url.query, keep_blank_values=True).get("after", ["0"])
                    if len(values) != 1 or not values[0].isdecimal():
                        raise ValueError("invalid event cursor")
                    self.reply(200, registry.events_since(int(values[0])))
            except AuthenticationError as exc:
                self.reply(401, {"error": str(exc)})
            except EventGapError as exc:
                self.reply(409, {"error": str(exc)})
            except ValueError:
                self.reply(400, {"error": "invalid event cursor"})

        def do_POST(self):
            try:
                url = urlsplit(self.path)
            except ValueError:
                self.reply(400, {"error": "invalid request path"})
                return
            parts = url.path.strip("/").split("/")
            register = url.path == "/v1/nodes/register"
            lifecycle = len(parts) == 4 and parts[:2] == ["v1", "nodes"] and parts[3] in {
                "heartbeat", "drain", "remove"
            }
            if not register and not lifecycle:
                self.reply(404, {"error": "not found"})
                return
            try:
                if register:
                    registry.authorize_join(self.bearer())
                    registration = NodeRegistration.model_validate(self.read_json())
                    result = registry.register(
                        registration,
                        join_token=self.bearer(),
                        node_token=self.headers.get("X-Node-Token", ""),
                    )
                    self.reply(200, result)
                    return
                node_id, action = unquote(parts[2], errors="strict"), parts[3]
                if action == "heartbeat":
                    result = registry.heartbeat(
                        node_id, Heartbeat.model_validate(self.read_json()), node_token=self.bearer()
                    )
                else:
                    request = SessionRequest.model_validate(self.read_json())
                    operation = registry.drain if action == "drain" else registry.remove
                    result = operation(node_id, request, node_token=self.bearer())
                self.reply(200, result)
            except AuthenticationError as exc:
                self.reply(401, {"error": str(exc)})
            except (ConflictError, EventGapError) as exc:
                self.reply(409, {"error": str(exc)})
            except CapacityError as exc:
                self.reply(503, {"error": str(exc)})
            except PayloadTooLarge as exc:
                self.reply(413, {"error": str(exc)})
            except (ValidationError, ValueError, UnicodeError, TimeoutError):
                self.reply(400, {"error": "invalid membership request"})

        def log_message(self, format, *args):
            pass

    return ThreadingHTTPServer((host, port), Handler)
