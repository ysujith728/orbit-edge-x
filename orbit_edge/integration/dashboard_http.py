"""Loopback-only dashboard snapshot and WebSocket adapter."""

import asyncio
from collections.abc import Callable
from itertools import count
from time import time_ns

from aiohttp import WSMsgType, web
from pydantic import BaseModel

from orbit_edge.cluster.models import Heartbeat, NodeRegistration, SessionRequest
from orbit_edge.cluster.registry import (
    AuthenticationError,
    CapacityError,
    ConflictError,
)
from orbit_edge.integration.scheduling_view import CursorExpired, SchedulingView
from orbit_edge.scheduler.models import Task
from shared.telemetry import RuntimeTelemetry


WORKER_PATHS = (
    "/v1/nodes/",
    "/v1/telemetry",
    "/v1/tracks",
    "/v1/streams",
    "/v1/wake",
)
LOCAL_NAMES = frozenset({"127.0.0.1", "localhost"})


class WorkerSample(BaseModel):
    heartbeat: Heartbeat
    telemetry: RuntimeTelemetry


def create_dashboard_app(
    view: SchedulingView,
    *,
    dashboard_origin: str = "http://127.0.0.1:5173",
    clock_ms: Callable[[], int] = lambda: time_ns() // 1_000_000,
    allow_worker_input: bool = False,
    allow_lan_workers: bool = False,
    dashboard_peers: frozenset[str] = frozenset({"127.0.0.1"}),
) -> web.Application:
    """Dashboard routes stay local. LAN peers may only POST authenticated worker input."""
    clients = 0
    assignment_epochs = count(1)

    @web.middleware
    async def local_dashboard(request, handler):
        peer = (
            request.transport.get_extra_info("peername") if request.transport else None
        )
        origin = request.headers.get("Origin")
        if (
            allow_lan_workers
            and peer
            and origin is None
            and (
                (request.method == "POST" and request.path.startswith(WORKER_PATHS))
                or (request.method == "GET" and request.path == "/v1/health")
            )
        ):
            return await handler(request)
        if (
            not peer
            or peer[0] not in dashboard_peers
            or request.host.split(":")[0] not in LOCAL_NAMES
            or origin not in (None, dashboard_origin, f"http://{request.host}")
        ):
            raise web.HTTPForbidden()
        return await handler(request)

    async def snapshot(request):
        return web.json_response(
            view.snapshot(clock_ms()),
            headers={
                "Access-Control-Allow-Origin": dashboard_origin,
                "Access-Control-Allow-Credentials": "true",
                "Cache-Control": "no-store",
                "Vary": "Origin",
            },
        )

    async def stream(request):
        nonlocal clients
        if clients >= 8:
            raise web.HTTPServiceUnavailable()
        clients += 1
        socket = web.WebSocketResponse(heartbeat=5, max_msg_size=1024)
        try:
            cursor = view.snapshot(clock_ms())["sequence"]
            await socket.prepare(request)
            while not socket.closed:
                for item in view.events_after(cursor, clock_ms()):
                    await asyncio.wait_for(socket.send_json(item), timeout=2)
                    cursor = item["sequence"]
                try:
                    message = await socket.receive(timeout=0.2)
                except TimeoutError:
                    continue
                if message.type in (WSMsgType.CLOSE, WSMsgType.CLOSED, WSMsgType.ERROR):
                    break
                if message.type in (WSMsgType.TEXT, WSMsgType.BINARY):
                    await socket.close(code=1008, message=b"read-only stream")
        except (CursorExpired, ConnectionError, TimeoutError):
            if socket.prepared and not socket.closed:
                await socket.close(code=1013, message=b"request a new snapshot")
        finally:
            clients -= 1
        return socket

    async def receive_worker_input(request):
        if request.headers.get("Origin") is not None:
            raise web.HTTPForbidden()
        scheme, _, token = request.headers.get("Authorization", "").partition(" ")
        if scheme.lower() != "bearer" or not token:
            raise web.HTTPUnauthorized()
        try:
            body = await request.json()
            if request.path == "/v1/nodes/register":
                registration = NodeRegistration.model_validate(body)
                result = view.enroll(
                    registration,
                    join_token=token,
                    node_token=request.headers.get("X-Node-Token", ""),
                )
                return web.json_response(result | {"head_time_ms": clock_ms()})
            if request.path == "/v1/placement":
                view.registry.authorize_join(token)
                task = Task.model_validate(body)
                now = clock_ms()
                if not 0 < task.deadline_ms - now <= 30_000:
                    raise ValueError("placement deadline must be within 30 seconds")
                decision = view.schedule(
                    task,
                    now,
                    leader_epoch=1,
                    assignment_epoch=next(assignment_epochs),
                )
                return web.json_response(decision.model_dump(mode="json"))
            if "node_id" in request.match_info:
                result = view.drain(
                    request.match_info["node_id"],
                    SessionRequest.model_validate(body),
                    node_token=token,
                    now_ms=clock_ms(),
                )
                return web.json_response(result)
            command = WorkerSample.model_validate(body)
            view.ingest_from_worker(
                command.telemetry,
                command.heartbeat,
                node_token=token,
                now_ms=clock_ms(),
            )
            return web.json_response(
                {
                    "accepted": True,
                    "event_id": str(command.telemetry.event_id),
                    "schema_version": command.telemetry.schema_version,
                    "head_time_ms": clock_ms(),
                }
            )
        except AuthenticationError as error:
            raise web.HTTPUnauthorized() from error
        except ConflictError as error:
            raise web.HTTPConflict(text=str(error)) from error
        except CapacityError as error:
            raise web.HTTPServiceUnavailable() from error
        except ValueError as error:
            raise web.HTTPBadRequest(text="invalid worker message") from error

    app = web.Application(middlewares=[local_dashboard], client_max_size=32_768)
    if allow_worker_input:
        app.router.add_post("/v1/nodes/register", receive_worker_input)
        app.router.add_post("/v1/telemetry", receive_worker_input)
        app.router.add_post("/v1/placement", receive_worker_input)
        app.router.add_post("/v1/nodes/{node_id}/drain", receive_worker_input)
    app.router.add_get("/v1/snapshot", snapshot)
    app.router.add_get("/v1/events/live", stream)
    return app
