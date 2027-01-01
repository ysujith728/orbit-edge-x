"""The full story on one computer with generated pictures and real local HTTP.

Two synthetic phones feed two workers. A red walker goes from phone-1 to phone-2.
A blue walker leaves phone-1 and never arrives, so an alert is raised. The demo then
asks the cameras a question and rehearses losing a laptop.
"""

import tempfile
import time
import webbrowser
from collections.abc import Callable
from pathlib import Path
from secrets import token_urlsafe

from orbit_edge.arrival import ArrivalMonitor
from orbit_edge.clips import ClipStore, can_encode
from orbit_edge.clips.ghost import WalkingPose
from orbit_edge.handover.models import Topology
from orbit_edge.pacing import PaceConfig
from orbit_edge.search.http import http_fetch

from .head import DASHBOARD, BackgroundHead, now_ms
from .site import Site
from .sources import BlockDetector, PolledSource, SyntheticWalkSource, Walk
from .worker import EdgeWorker

RED, BLUE = (0, 0, 220), (210, 40, 20)


def demo_topology() -> Topology:
    return Topology.model_validate({"edges": [{
        "source_camera_id": "phone-1", "target_camera_id": "phone-2",
        "exit_zone": {"x1": 0.6, "y1": 0, "x2": 1, "y2": 1}, "direction": "right",
        "transit_min_ms": 500, "transit_max_ms": 3_000, "reference_speed": 0.4,
    }]})


def demo_site() -> Site:
    return Site.model_validate({
        "name": "Demo building",
        "cameras": [
            {"camera_id": "phone-1", "name": "Ground floor", "x": 8, "y": 86},
            {"camera_id": "phone-2", "name": "First floor", "x": 90, "y": 12},
        ],
        "hidden_areas": [{
            "source_camera_id": "phone-1", "target_camera_id": "phone-2",
            "name": "Main stairs",
        }],
    })


def wait_for(check: Callable[[], bool], timeout_s: float) -> bool:
    end = time.monotonic() + timeout_s
    while time.monotonic() < end:
        if check():
            return True
        time.sleep(0.1)
    return False


def synthetic_worker(
    node_id, camera_id, walks, *, start, head_url, join_token, data_dir, pace=None
):
    source = PolledSource(SyntheticWalkSource(camera_id, walks, start=start), camera_id)
    return EdgeWorker(
        node_id=node_id, head_url=head_url, join_token=join_token,
        node_token=token_urlsafe(24), cameras={camera_id: (source, "synthetic")},
        detector=BlockDetector(), model="block-fixture", data_dir=data_dir,
        pace=pace or PaceConfig(idle_fps=3, active_fps=8, hold_ms=1_500), synthetic=True,
        clips=ClipStore(synthetic=True) if can_encode() else None, pose=WalkingPose(),
    )


def run_demo(
    *,
    port: int = 0,
    hold: bool = False,
    open_browser: bool = False,
    say: Callable[[str], None] = print,
) -> dict:
    token = token_urlsafe(24)
    head = BackgroundHead(
        demo_topology(), token, port=port, site=demo_site(),
        arrivals=ArrivalMonitor(grace_ms=1_000),
    )
    url = head.start()
    view = head.view
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        begin = time.monotonic() + 3
        # Repeat the story while the demo is held open for the dashboard.
        rounds = 200 if hold else 1
        first = [
            walk for n in range(rounds) for walk in
            (Walk(n * 16, 2, RED), Walk(n * 16 + 7, 2, BLUE))
        ]
        second = [Walk(n * 16 + 3.5, 2, RED) for n in range(rounds)]
        workers = [
            synthetic_worker(node, camera, walks, start=begin, head_url=url,
                             join_token=token, data_dir=Path(folder))
            for node, camera, walks in (
                ("laptop-a", "phone-1", first), ("laptop-b", "phone-2", second)
            )
        ]
        try:
            for worker in workers:
                worker.start()
            say(f"Head: {url}  (synthetic pictures, real local HTTP)")
            joined = wait_for(lambda: all(w.head_reachable for w in workers), 10)
            say(f"Both laptops joined: {joined}")
            arrived = wait_for(lambda: view.arrival_counts["arrived"] >= 1, 15)
            say(f"Red walker reached phone-2: {arrived}")
            missed = wait_for(lambda: view.arrival_counts["missing"] >= 1, 20)
            say(f"Blue walker never arrived, alert raised: {missed}")
            answer, _ = view.ask("blue person last 5 minutes", now_ms(), http_fetch(token))
            say(f"Asked for a blue person: {len(answer.sightings)} sighting(s)")
            report = view.rehearse_failure("laptop-a", now_ms())
            say(f"What if laptop-a fails? {report.verdict}")
            snapshot = view.snapshot(now_ms())
            result = {
                "mode": "single host; synthetic pictures; real loopback HTTP",
                "joined": joined,
                "arrived_on_time": view.arrival_counts["arrived"],
                "missing_alerts": view.arrival_counts["missing"],
                "alert": next(iter(snapshot["alerts"]), None),
                "search": answer.model_dump(mode="json"),
                "what_if": report.model_dump(mode="json"),
                "links": snapshot["links"],
                "report": view.report(now_ms()),
                "workers": [worker.status() for worker in workers],
            }
            if hold:
                if DASHBOARD.is_dir():
                    say(f"Dashboard: open {url} in a browser on this computer.")
                    if open_browser:
                        webbrowser.open(url)
                else:
                    say("Dashboard: run npm ci and npm run build in the dashboard folder,")
                    say("then start this demo again.")
                say("The story repeats every 16 seconds. Press Ctrl+C to stop.")
                try:
                    while True:
                        time.sleep(1)
                except KeyboardInterrupt:
                    pass
            return result
        finally:
            for worker in workers:
                worker.stop()
            head.stop()
