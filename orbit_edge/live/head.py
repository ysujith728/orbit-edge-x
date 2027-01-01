"""Run the live Head in the foreground or on a background thread."""

import asyncio
import time
from pathlib import Path
from threading import Event, Thread

from aiohttp import web

from orbit_edge.arrival import ArrivalMonitor
from orbit_edge.clips import write_grant
from orbit_edge.cluster.registry import ClusterRegistry
from orbit_edge.handover.models import Topology
from orbit_edge.incidents import IncidentStore
from orbit_edge.search.http import http_fetch

from .http import create_live_app
from .site import Site
from .view import LiveView

DASHBOARD = Path(__file__).parents[2] / "dashboard" / "dist"


def now_ms() -> int:
    return time.time_ns() // 1_000_000


def build_head(
    topology: Topology,
    join_token: str,
    *,
    arrivals: ArrivalMonitor | None = None,
    site: Site | None = None,
    incident_path: str | Path = ":memory:",
    **options,
) -> tuple[LiveView, web.Application]:
    view = LiveView(
        ClusterRegistry(join_token),
        topology,
        clock_ms=now_ms,
        arrivals=arrivals,
        incidents=IncidentStore(incident_path),
        site=site,
    )
    app = create_live_app(
        view,
        fetch=http_fetch(join_token),
        clock_ms=now_ms,
        dashboard_dir=DASHBOARD,
        sign=lambda grant: write_grant(join_token, grant),
        **options,
    )
    return view, app


class BackgroundHead:
    """A real Head on loopback, for the demo and end-to-end tests."""

    def __init__(self, topology: Topology, join_token: str, *, port: int = 0, **options):
        self.view, self._app = build_head(topology, join_token, **options)
        self._port = port
        self._loop = asyncio.new_event_loop()
        self._ready = Event()
        self._error: BaseException | None = None
        self._thread = Thread(target=self._serve, daemon=True)

    def _serve(self) -> None:
        asyncio.set_event_loop(self._loop)
        runner = web.AppRunner(self._app)

        async def start():
            await runner.setup()
            site = web.TCPSite(runner, "127.0.0.1", self._port)
            await site.start()
            self._port = site._server.sockets[0].getsockname()[1]

        try:
            self._loop.run_until_complete(start())
        except BaseException as error:  # noqa: BLE001 - reported to the caller
            self._error = error
            self._ready.set()
            return
        self._ready.set()
        self._loop.run_forever()
        self._loop.run_until_complete(runner.cleanup())
        self._loop.close()

    def start(self) -> str:
        self._thread.start()
        self._ready.wait(10)
        if self._error:
            raise self._error
        return f"http://127.0.0.1:{self._port}"

    @property
    def port(self) -> int:
        return self._port

    def stop(self) -> None:
        self._loop.call_soon_threadsafe(self._loop.stop)
        self._thread.join(timeout=10)
