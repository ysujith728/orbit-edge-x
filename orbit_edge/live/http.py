"""Head HTTP routes for the live slice, added to the INT-02 dashboard server."""

import asyncio
from uuid import UUID

from aiohttp import web

from orbit_edge.cluster.registry import AuthenticationError, ConflictError
from orbit_edge.handover.models import TrackEvent
from orbit_edge.integration.dashboard_http import create_dashboard_app
from orbit_edge.search.federated import Fetch

from .messages import StreamUpdate
from .view import LiveView

TICK_S = 0.5


def create_live_app(
    view: LiveView,
    *,
    fetch: Fetch,
    clock_ms,
    dashboard_origin: str = "http://127.0.0.1:5173",
    allow_lan_workers: bool = False,
    dashboard_peers: frozenset[str] = frozenset({"127.0.0.1"}),
) -> web.Application:
    app = create_dashboard_app(
        view,
        dashboard_origin=dashboard_origin,
        clock_ms=clock_ms,
        allow_worker_input=True,
        allow_lan_workers=allow_lan_workers,
        dashboard_peers=dashboard_peers,
    )

    def answer(data: dict) -> web.Response:
        return web.json_response(data, headers={
            "Access-Control-Allow-Origin": dashboard_origin,
            "Access-Control-Allow-Credentials": "true",
            "Cache-Control": "no-store",
            "Vary": "Origin",
        })

    def bearer(request: web.Request) -> str:
        scheme, _, token = request.headers.get("Authorization", "").partition(" ")
        if scheme.lower() != "bearer" or not token:
            raise web.HTTPUnauthorized()
        return token

    async def worker_input(request: web.Request) -> web.Response:
        token = bearer(request)
        try:
            body = await request.json()
            if request.path == "/v1/streams":
                update = StreamUpdate.model_validate(body)
                view.registry.verify_session(
                    update.node_id, update.session_id, node_token=token
                )
                view.update_streams(update, clock_ms())
                return web.json_response({"accepted": True, "schema_version": 1})
            event = TrackEvent.model_validate(body)
            session = UUID(request.headers.get("X-Session-Id", ""))
            view.registry.verify_session(event.node_id, session, node_token=token)
            fresh = view.ingest_track(event, clock_ms())
        except AuthenticationError as error:
            raise web.HTTPUnauthorized() from error
        except ConflictError as error:
            raise web.HTTPConflict(text=str(error)) from error
        except ValueError as error:
            raise web.HTTPBadRequest(text="invalid worker message") from error
        return web.json_response(
            {"event_id": str(event.event_id), "accepted": True, "duplicate": not fresh}
        )

    async def ask(request: web.Request) -> web.Response:
        try:
            result, ignored = await asyncio.to_thread(
                view.ask, request.query.get("q", ""), clock_ms(), fetch
            )
        except ValueError as error:
            raise web.HTTPBadRequest(
                text=str(error), headers={"Access-Control-Allow-Origin": dashboard_origin,
                                          "Access-Control-Allow-Credentials": "true"},
            ) from error
        return answer(
            result.model_dump(mode="json")
            | {"complete": result.complete, "ignored_words": ignored}
        )

    async def rehearse(request: web.Request) -> web.Response:
        try:
            report = view.rehearse_failure(request.query.get("node", ""), clock_ms())
        except ValueError as error:
            raise web.HTTPNotFound(
                text=str(error), headers={"Access-Control-Allow-Origin": dashboard_origin,
                                          "Access-Control-Allow-Credentials": "true"},
            ) from error
        return answer(report.model_dump(mode="json"))

    async def ticker(_app):
        """Expire windows and heartbeats even when no dashboard is open."""

        async def run():
            while True:
                view.snapshot(clock_ms())
                await asyncio.sleep(TICK_S)

        task = asyncio.create_task(run())
        yield
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)

    app.router.add_post("/v1/tracks", worker_input)
    app.router.add_post("/v1/streams", worker_input)
    app.router.add_get("/v1/ask", ask)
    app.router.add_get("/v1/what-if", rehearse)
    app.cleanup_ctx.append(ticker)
    return app
