"""Head HTTP routes for the live slice, added to the INT-02 dashboard server."""

import asyncio
from collections.abc import Callable
from pathlib import Path
from uuid import UUID

from aiohttp import web

from orbit_edge.clips import Grant
from orbit_edge.clips.http import GHOST, INDEX, PICTURE
from orbit_edge.cluster.registry import AuthenticationError, ConflictError
from orbit_edge.handover.models import TrackEvent
from orbit_edge.incidents import Review
from orbit_edge.integration.dashboard_http import create_dashboard_app
from orbit_edge.search.federated import Fetch

from .messages import StreamUpdate, WakeRequest
from .report import to_markdown
from .view import LiveView

TICK_S = 0.5
CLIP_LINK_MS = 300_000
LIVE_LINK_MS = 60_000


def create_live_app(
    view: LiveView,
    *,
    fetch: Fetch,
    clock_ms,
    dashboard_origin: str = "http://127.0.0.1:5173",
    allow_lan_workers: bool = False,
    dashboard_peers: frozenset[str] = frozenset({"127.0.0.1"}),
    dashboard_dir: Path | None = None,
    sign: Callable[[Grant], str] | None = None,
) -> web.Application:
    app = create_dashboard_app(
        view,
        dashboard_origin=dashboard_origin,
        clock_ms=clock_ms,
        allow_worker_input=True,
        allow_lan_workers=allow_lan_workers,
        dashboard_peers=dashboard_peers,
    )

    cors = {
        "Access-Control-Allow-Origin": dashboard_origin,
        "Access-Control-Allow-Credentials": "true",
        "Cache-Control": "no-store",
        "Vary": "Origin",
    }

    def answer(data: dict) -> web.Response:
        return web.json_response(data, headers=cors)

    def bearer(request: web.Request) -> str:
        scheme, _, token = request.headers.get("Authorization", "").partition(" ")
        if scheme.lower() != "bearer" or not token:
            raise web.HTTPUnauthorized()
        return token

    async def worker_input(request: web.Request) -> web.Response:
        token = bearer(request)
        try:
            body = await request.json()
            if request.path == "/v1/wake":
                poll = WakeRequest.model_validate(body)
                view.registry.verify_session(
                    poll.node_id, poll.session_id, node_token=token
                )
                now = clock_ms()
                return web.json_response(
                    {"wake": view.wake_list(poll.node_id, now), "head_time_ms": now}
                )
            view.note_bytes(request.content_length or 0)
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

    async def clip_link(request: web.Request) -> web.Response:
        """Say where to open a clip. The pictures themselves never pass through the Head."""
        query, now = request.query, clock_ms()
        camera_id = query.get("camera", "")
        try:
            node_id, endpoint = view.clip_owner(camera_id, now)
            kind = query.get("live") or "clip"
            if kind not in {"clip", "video", "ghost"}:
                raise ValueError("unknown view")
            clip = kind == "clip"
            since, until = (int(query["since"]), int(query["until"])) if clip else (0, 0)
            expires = now + (CLIP_LINK_MS if clip else LIVE_LINK_MS)
            signed = sign(Grant(
                "live" if kind == "video" else kind, camera_id, since, until, expires
            ))
        except ConnectionError as error:
            raise web.HTTPServiceUnavailable(text=str(error), headers=cors) from error
        except (KeyError, ValueError) as error:
            raise web.HTTPBadRequest(text="unknown camera or time", headers=cors) from error
        base = endpoint.rstrip("/")
        return answer({
            "schema_version": 1, "node_id": node_id, "expires_ms": expires,
            "index_url": f"{base}{INDEX}?{signed}" if clip else None,
            "picture_url": None if kind == "ghost" else f"{base}{PICTURE}?{signed}",
            "ghost_url": f"{base}{GHOST}?{signed}" if kind == "ghost" else None,
        })

    async def operator_action(request: web.Request) -> web.Response:
        """Only JSON is accepted, so another website cannot post a plain form here."""
        try:
            if request.content_type != "application/json":
                raise ValueError("send JSON")
            body = await request.json()
            if not isinstance(body, dict):
                raise ValueError("send a JSON object")
            if "alert_id" in request.match_info:
                review = Review.model_validate(body)
                return answer(
                    view.review_alert(request.match_info["alert_id"], review, clock_ms())
                )
            return answer({"id": view.log_missed(str(body.get("note", "")), clock_ms())})
        except KeyError as error:
            raise web.HTTPNotFound(text="unknown alert", headers=cors) from error
        except ValueError as error:
            raise web.HTTPBadRequest(text="invalid request", headers=cors) from error

    async def preflight(_request: web.Request) -> web.Response:
        return web.Response(status=204, headers=cors | {
            "Access-Control-Allow-Methods": "POST",
            "Access-Control-Allow-Headers": "Content-Type",
        })

    async def health(_request: web.Request) -> web.Response:
        return web.json_response({"status": "ok", "head_time_ms": clock_ms()})

    async def history(_request: web.Request) -> web.Response:
        return answer({"nodes": view.history(clock_ms())})

    async def report(request: web.Request) -> web.Response:
        data = view.report(clock_ms())
        if request.query.get("format") == "markdown":
            return web.Response(
                text=to_markdown(data), content_type="text/markdown", headers=cors
            )
        return answer(data)

    async def close_view(_app: web.Application) -> None:
        view.close()

    async def ticker(_app):
        """Expire windows and heartbeats even when no dashboard is open."""

        async def run():
            while True:
                view.snapshot(clock_ms())
                await asyncio.sleep(TICK_S)

        def quiet_disconnects(loop, context):
            """Windows reports every closed browser tab as an error."""
            if not isinstance(context.get("exception"), ConnectionResetError):
                loop.default_exception_handler(context)

        asyncio.get_running_loop().set_exception_handler(quiet_disconnects)
        task = asyncio.create_task(run())
        yield
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)

    app.router.add_post("/v1/tracks", worker_input)
    app.router.add_post("/v1/streams", worker_input)
    app.router.add_post("/v1/wake", worker_input)
    app.router.add_get("/v1/health", health)
    app.router.add_get("/v1/history", history)
    app.router.add_get("/v1/report", report)
    for path in ("/v1/alerts/missed", "/v1/alerts/{alert_id}/review"):
        app.router.add_post(path, operator_action)
        app.router.add_options(path, preflight)
    app.on_cleanup.append(close_view)
    if dashboard_dir and (dashboard_dir / "index.html").is_file():
        page = dashboard_dir / "index.html"

        async def index(_request: web.Request) -> web.FileResponse:
            return web.FileResponse(page, headers={"Cache-Control": "no-cache"})

        app.router.add_get("/", index)
        app.router.add_static("/assets", dashboard_dir / "assets")
    app.router.add_get("/v1/ask", ask)
    app.router.add_get("/v1/what-if", rehearse)
    if sign:
        app.router.add_get("/v1/clips/link", clip_link)
    app.cleanup_ctx.append(ticker)
    return app
