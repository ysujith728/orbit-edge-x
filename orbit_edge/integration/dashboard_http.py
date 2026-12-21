"""Loopback-only dashboard snapshot and WebSocket adapter."""

import asyncio
from collections.abc import Callable
from time import time_ns

from aiohttp import WSMsgType, web

from orbit_edge.integration.scheduling_view import CursorExpired, SchedulingView


def create_dashboard_app(
    view: SchedulingView,
    *,
    dashboard_origin: str = "http://127.0.0.1:5173",
    clock_ms: Callable[[], int] = lambda: time_ns() // 1_000_000,
) -> web.Application:
    clients = 0

    @web.middleware
    async def local_dashboard(request, handler):
        peer = (
            request.transport.get_extra_info("peername") if request.transport else None
        )
        origin = request.headers.get("Origin")
        if (
            not peer
            or peer[0] != "127.0.0.1"
            or request.host.split(":")[0] != "127.0.0.1"
            or (origin is not None and origin != dashboard_origin)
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

    app = web.Application(middlewares=[local_dashboard])
    app.router.add_get("/v1/snapshot", snapshot)
    app.router.add_get("/v1/events/live", stream)
    return app
