"""End-to-end checks over real loopback HTTP with generated pictures."""

import json
import time
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest

numpy = pytest.importorskip("numpy")

from orbit_edge.analytics.tracking import LocalTracker
from orbit_edge.handover.models import Topology
from orbit_edge.live.demo import RED, demo_topology, run_demo, synthetic_worker, wait_for
from orbit_edge.live.head import BackgroundHead
from orbit_edge.live.sources import BlockDetector, Walk
from orbit_edge.live.worker import HeadClock
from orbit_edge.search import SearchQuery
from src.edge_ai.inference import InferenceRunner
from src.edge_ai.video_source import Frame

TOKEN = "join-token-for-tests"


def get(url):
    with urlopen(url, timeout=5) as response:
        return json.load(response)


def worker(url, folder, *, node="laptop-a", camera="phone-1", token=TOKEN, walks=None):
    walks = walks or [Walk(n * 2.5, 2, RED) for n in range(40)]
    return synthetic_worker(
        node, camera, walks, start=time.monotonic(), head_url=url,
        join_token=token, data_dir=folder,
    )


def test_demo_story():
    result = run_demo(say=lambda _: None)
    assert result["joined"]
    assert result["arrived_on_time"] == 1
    assert result["missing_alerts"] == 1
    assert result["alert"]["synthetic"] is True
    assert [row["camera_id"] for row in result["search"]["sightings"]] == ["phone-1"]
    assert result["search"]["unavailable"] == []
    assert result["what_if"]["cameras"][0]["moves_to"] == "laptop-b"
    assert {link["kind"] for link in result["links"]} >= {"stream", "control"}


def test_head_outage_keeps_events_and_replays_them_once(tmp_path):
    head = BackgroundHead(demo_topology(), TOKEN)
    url = head.start()
    edge = worker(url, tmp_path)
    edge.start()
    try:
        assert wait_for(lambda: len(head.view._event_ids) > 3, 10)
        port = head.port
        head.stop()
        assert wait_for(lambda: not edge.head_reachable, 10)
        assert wait_for(lambda: (edge.status()["events_waiting"] or 0) > 10, 15)
        waiting = edge.status()["events_waiting"]
        head = BackgroundHead(demo_topology(), TOKEN, port=port)
        head.start()
        assert wait_for(lambda: edge.head_reachable, 10)
        assert wait_for(lambda: len(head.view._event_ids) >= waiting, 15)
        assert wait_for(lambda: edge.status()["events_waiting"] < waiting, 15)
        assert edge.status()["events_dropped"] == 0
    finally:
        edge.stop()
        head.stop()


def test_wrong_token_is_refused_and_api_checks_ownership(tmp_path):
    head = BackgroundHead(demo_topology(), TOKEN)
    url = head.start()
    intruder = worker(url, tmp_path, node="intruder", token="wrong-token-wrong-token")
    edge = worker(url, tmp_path)
    try:
        intruder.start()
        edge.start()
        assert wait_for(lambda: intruder.camera_errors.get("head") == "enrollment_refused", 10)
        assert wait_for(lambda: edge.head_reachable, 10)
        assert [node["node_id"] for node in get(f"{url}/v1/snapshot")["nodes"]] == ["laptop-a"]

        event = {
            "event_id": "11111111-1111-4111-8111-111111111111", "node_id": "laptop-a",
            "camera_id": "someone-elses", "timestamp_ms": 1, "local_track_id": "1",
            "label": "person", "bbox": [0.1, 0.1, 0.2, 0.2], "synthetic": True,
        }
        for token, status in ((edge._node_token, 400), ("not-the-node-token", 401)):
            request = Request(
                f"{url}/v1/tracks", data=json.dumps(event).encode(),
                headers={"Authorization": f"Bearer {token}", "X-Session-Id": edge._session},
            )
            with pytest.raises(HTTPError) as refused:
                urlopen(request, timeout=5)
            assert refused.value.code == status
        for path in ("/v1/ask?q=hello", "/v1/what-if?node=nobody"):
            with pytest.raises(HTTPError) as bad:
                get(url + path)
            assert bad.value.code in {400, 404}
    finally:
        intruder.stop()
        edge.stop()
        head.stop()


def test_lost_laptop_turns_links_down_and_is_recorded(tmp_path):
    head = BackgroundHead(demo_topology(), TOKEN)
    edge = worker(head.start(), tmp_path)
    edge.start()

    def snapshot():
        return head.view.snapshot(time.time_ns() // 1_000_000)

    def statuses():
        return {link["id"]: link["status"] for link in snapshot()["links"]}

    try:
        live = {"stream:phone-1": "live", "control:laptop-a": "live"}
        assert wait_for(lambda: statuses() == live, 10)
        edge.stop()
        assert wait_for(lambda: set(statuses().values()) == {"down"}, 10)
        titles = [item["title"] for item in snapshot()["activity"]]
        assert titles == ["Laptop joined", "Laptop went offline"]
    finally:
        head.stop()


def test_skipped_camera_frames_do_not_split_one_person_into_many(tmp_path):
    edge = worker("http://127.0.0.1:9", tmp_path)
    tracker = LocalTracker()
    runner = InferenceRunner("laptop-a", None, BlockDetector(), synthetic=True)
    try:
        for analysed in range(1, 6):
            pixels = numpy.zeros((120, 160, 3), dtype="uint8")
            pixels[30:90, 50 + analysed : 70 + analysed] = RED
            # A 30 FPS phone analysed at 5 FPS: captured numbers jump by six.
            frame = Frame(pixels, "phone-1", analysed * 6, 1_000 + analysed * 200)
            edge._track(tracker, frame, runner.infer_frame(frame), analysed)
        assert len(edge.index.search(SearchQuery(since_ms=0, until_ms=10**15))) == 1
    finally:
        edge._server.server_close()
        edge.index.close()


def test_clock_offset_uses_the_fastest_reply():
    clock = HeadClock()
    clock.update(1_000, 1_400, 6_350)
    clock.update(2_000, 2_010, 7_005)
    assert clock.offset_ms == 5_000


def test_example_topology_is_valid():
    path = Path(__file__).parents[2] / "examples" / "two-phones.json"
    assert Topology.model_validate_json(path.read_text(encoding="utf-8")).edges
