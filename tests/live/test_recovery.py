"""Failures found in review that would have shown up with two real laptops."""

import json
import socket
import time
from http.client import IncompleteRead
from pathlib import Path
from threading import Thread
from urllib.request import Request, urlopen

import pytest

numpy = pytest.importorskip("numpy")

from orbit_edge.analytics.tracking import LocalTracker
from orbit_edge.live import check as checks
from orbit_edge.live import worker as worker_module
from orbit_edge.live.acceptance import NAMES, rehearse
from orbit_edge.live.demo import RED, demo_topology, synthetic_worker, wait_for
from orbit_edge.live.head import BackgroundHead, now_ms
from orbit_edge.live.messages import StreamUpdate
from orbit_edge.live.sources import BlockDetector, Walk
from orbit_edge.reliability.outbox import DurableOutbox
from orbit_edge.search import SearchQuery
from orbit_edge.search.http import OwnPortServer
from src.edge_ai.inference import InferenceRunner
from src.edge_ai.phone_stream import NewestFrameSource
from src.edge_ai.video_source import Frame

TOKEN = "join-token-for-tests"
ALL = SearchQuery(since_ms=0, until_ms=10**15)


def make(url, folder, *, camera="phone-1", walks=(), node="laptop-a"):
    return synthetic_worker(node, camera, list(walks), start=time.monotonic(), head_url=url,
                            join_token=TOKEN, data_dir=folder)


def see_someone(edge):
    tracker = LocalTracker()
    runner = InferenceRunner("laptop-a", None, BlockDetector(), synthetic=True)
    for step in range(1, 5):
        pixels = numpy.zeros((120, 160, 3), dtype="uint8")
        pixels[30:90, 50 + step : 70 + step] = RED
        frame = Frame(pixels, "phone-1", step, 1_000 + step * 200)
        edge._track(tracker, frame, runner.infer_frame(frame), step)


def test_a_restarted_laptop_does_not_reuse_old_track_numbers(tmp_path):
    names = []
    for _ in range(2):
        edge = make("http://127.0.0.1:9", tmp_path)
        try:
            see_someone(edge)
            names.append({row.local_track_id for row in edge.index.search(ALL)})
        finally:
            edge._server.server_close()
            edge.index.close()
    assert len(names[1]) == 2, "the second run adds a new person instead of repeating the first"


def test_records_for_a_renamed_camera_do_not_hold_back_live_ones(tmp_path):
    """Old records of a camera name that the Head no longer accepts."""
    old = make("http://127.0.0.1:9", tmp_path, camera="old-name")
    see_someone(old)
    with DurableOutbox(tmp_path / "laptop-a-outbox.sqlite", worker_module.OUTBOX) as outbox:
        while not old._events.empty():
            event = old._events.get_nowait()
            outbox.enqueue(event.model_copy(update={"camera_id": "old-name"}))
        stuck = outbox.stats().pending_count
    old._server.server_close()
    old.index.close()
    assert stuck > 0

    head = BackgroundHead(demo_topology(), TOKEN)
    edge = make(head.start(), tmp_path, walks=[Walk(n * 2.5, 2, RED) for n in range(20)])
    edge.start()
    try:
        assert wait_for(lambda: edge.events_refused == stuck, 10)
        assert wait_for(lambda: len(head.view._event_ids) > 5, 10)
        assert edge.head_reachable and edge.status()["events_waiting"] < 5
    finally:
        edge.stop()
        head.stop()


def test_a_refused_laptop_says_why_and_keeps_trying(tmp_path):
    head = BackgroundHead(demo_topology(), TOKEN)
    url = head.start()
    first, second = make(url, tmp_path), make(url, tmp_path, node="laptop-c")
    try:
        first.start()
        assert wait_for(lambda: first.head_reachable, 10)
        second.start()
        assert wait_for(lambda: second.status()["head_error"] is not None, 10)
        assert second.status()["head_error"].startswith("409")
        assert "head" not in second.camera_errors
    finally:
        first.stop()
        second.stop()
        head.stop()


def test_a_reply_that_is_cut_off_counts_as_an_absent_head(tmp_path, monkeypatch):
    edge = make("http://127.0.0.1:9", tmp_path)

    def cut_off(*_args, **_kwargs):
        raise IncompleteRead(b"{")

    monkeypatch.setattr(worker_module, "urlopen", cut_off)
    try:
        with pytest.raises(ConnectionError):
            edge._post("/v1/telemetry", {}, "token")
    finally:
        edge._server.server_close()
        edge.index.close()


def test_unsent_records_survive_a_stop(tmp_path):
    edge = make("http://127.0.0.1:9", tmp_path)
    for thread in edge._threads:
        thread.start()
    see_someone(edge)
    made = edge._events.qsize() + (edge.status()["events_waiting"] or 0)
    edge.stop()
    with DurableOutbox(tmp_path / "laptop-a-outbox.sqlite", worker_module.OUTBOX) as outbox:
        assert made > 0 and outbox.stats().pending_count >= made


def test_a_finished_clip_rests_its_reader():
    class Ended:
        def isOpened(self):  # noqa: N802 - OpenCV interface
            return False

        def release(self):
            pass

    source = NewestFrameSource("clip", "phone-1", open_capture=lambda _: Ended(), reconnect=False)
    assert wait_for(lambda: source.stats().status == "closed", 2)
    started = time.monotonic()
    assert source.read(0.2) is None
    assert time.monotonic() - started >= 0.15
    source.close()


def test_two_workers_cannot_share_a_port():
    server = OwnPortServer(("0.0.0.0", 0), None)
    try:
        assert not checks.check_port(server.server_port).ok
        with pytest.raises(OSError):
            OwnPortServer(("0.0.0.0", server.server_port), None)
    finally:
        server.server_close()
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        free = probe.getsockname()[1]
    assert checks.check_port(free).ok


def test_pictures_analysed_keeps_growing_when_a_laptop_restarts(tmp_path):
    head = BackgroundHead(demo_topology(), TOKEN)
    url = head.start()
    try:
        request = Request(f"{url}/v1/nodes/register", data=json.dumps({
            "node_id": "laptop-a", "endpoint": "http://127.0.0.1:8766", "cameras": ["phone-1"],
            "capabilities": {"cpu_cores": 4, "memory_bytes": 1, "providers": ["cpu"], "models": []},
        }).encode(), headers={"Authorization": f"Bearer {TOKEN}", "X-Node-Token": "n" * 20,
                              "Content-Type": "application/json"})
        with urlopen(request, timeout=5) as reply:
            session = json.load(reply)["session_id"]
        for analysed in (820, 20, 35):
            head.view.update_streams(StreamUpdate.model_validate({
                "node_id": "laptop-a", "session_id": session, "streams": [{
                    "camera_id": "phone-1", "kind": "synthetic", "status": "live", "fps": 5,
                    "frames_received": 1, "frames_skipped": 0, "reconnects": 0,
                    "analysed": analysed}],
            }), now_ms())
        assert head.view.report(now_ms())["totals"]["pictures_analysed"] == 855
    finally:
        head.stop()


def test_the_rehearsal_passes_every_check_and_says_it_is_generated(tmp_path: Path):
    lines = []
    results = rehearse(tmp_path, outage_s=3, say=lines.append)
    failed = [line for line, result in zip(lines, lines, strict=True) if not result.startswith("PASSED")]
    skips = {"VIDEO-1", "VIDEO-2"}  # They need OpenCV, which is optional.
    assert not [line for line in failed if not any(case in line for case in skips)], failed
    assert [result.case for result in results] == list(NAMES)
    saved = json.loads((tmp_path / "acceptance.json").read_text(encoding="utf-8"))
    assert saved["mode"] == "rehearsal" and "generated" in saved["note"]
