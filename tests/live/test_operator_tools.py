"""Report, reviews, wake-up, site names and pre-run checks."""

import json
import time
from types import SimpleNamespace
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from uuid import uuid4

import pytest

pytest.importorskip("numpy")

from orbit_edge.arrival import ArrivalMonitor
from orbit_edge.handover.models import HandoverHint, SourceTrack, TrackEvent
from orbit_edge.live import check as checks
from orbit_edge.live.demo import BLUE, demo_site, demo_topology, synthetic_worker, wait_for
from orbit_edge.live.head import BackgroundHead, now_ms
from orbit_edge.live.report import spread, to_markdown
from orbit_edge.live.site import SiteFile
from orbit_edge.live.sources import Walk
from orbit_edge.pacing import PaceConfig
from src.edge_ai.phone_stream import NewestFrameSource

TOKEN = "join-token-for-tests"


def get(url):
    with urlopen(url, timeout=5) as response:
        return json.load(response)


def post(url, body, **headers):
    request = Request(url, data=json.dumps(body).encode(),
                      headers={"Content-Type": "application/json", **headers})
    with urlopen(request, timeout=5) as response:
        return json.load(response)


def test_missing_person_is_named_by_place_reviewed_scored_and_remembered(tmp_path):
    log = tmp_path / "incidents.sqlite"
    options = {"site": demo_site(), "incident_path": log}
    head = BackgroundHead(demo_topology(), TOKEN, arrivals=ArrivalMonitor(grace_ms=0), **options)
    url = head.start()
    start = time.monotonic() + 2
    workers = [
        synthetic_worker(node, camera, walks, start=start, head_url=url,
                         join_token=TOKEN, data_dir=tmp_path)
        for node, camera, walks in (
            ("laptop-a", "phone-1", [Walk(0, 2, BLUE)]), ("laptop-b", "phone-2", []))
    ]
    try:
        for worker in workers:
            worker.start()
        # The prediction made by one laptop wakes the camera on the other.
        assert wait_for(lambda: workers[1].status()["pace"]["phone-2"] == "waking", 12)

        def shown_awake():
            health = {row["camera_id"]: row["pace"] for row in head.view._cameras_health}
            return health.get("phone-2") == "waking"

        assert wait_for(shown_awake, 1.5)
        assert wait_for(lambda: get(f"{url}/v1/snapshot")["alerts"], 12)
        (alert,) = get(f"{url}/v1/snapshot")["alerts"]
        assert alert["detail"] == ("A person left Ground floor and was expected at First floor. "
                                   "Please check: Main stairs.")

        reviewed = post(f"{url}/v1/alerts/{alert['id']}/review",
                        {"verdict": "real", "note": "sat on the stairs"})
        assert reviewed["review"]["verdict"] == "real"
        post(f"{url}/v1/alerts/missed", {"note": "second walker"})
        report = get(f"{url}/v1/report")
        assert report["synthetic"] is True
        assert (report["score"]["precision"], report["score"]["recall"]) == (1, 0.5)
        assert report["totals"]["records"] > 0 and report["totals"]["text_bytes"] > 0
        assert report["delay_ms"]["median"] < 2_000
        assert {row["pace"] for row in report["cameras"]} <= {"idle", "waking", "active"}
        with urlopen(f"{url}/v1/report?format=markdown", timeout=5) as response:
            text = response.read().decode()
        assert "Generated pictures. This is not evidence" in text
        rows = get(f"{url}/v1/history")["nodes"]["laptop-a"]
        assert rows and rows[-1]["forecast_pct"] is not None
    finally:
        for worker in workers:
            worker.stop()
        head.stop()

    again = BackgroundHead(demo_topology(), TOKEN, **options)
    try:
        (restored,) = get(f"{again.start()}/v1/snapshot")["alerts"]
        assert restored["review"]["note"] == "sat on the stairs"
    finally:
        again.stop()


def test_operator_actions_reject_other_websites_forms_and_unknown_alerts():
    head = BackgroundHead(demo_topology(), TOKEN)
    url = head.start()
    try:
        for path, body, headers, status in (
            ("/v1/alerts/missed", {}, {"Origin": "http://evil.example"}, 403),
            ("/v1/alerts/missed", {}, {"Content-Type": "text/plain"}, 400),
            ("/v1/alerts/nobody/review", {"verdict": "real"}, {}, 404),
            ("/v1/alerts/nobody/review", {"verdict": "maybe"}, {}, 400),
            ("/v1/wake", {}, {}, 401),
        ):
            with pytest.raises(HTTPError) as refused:
                post(url + path, body, **headers)
            assert refused.value.code == status, path
        assert post(f"{url}/v1/alerts/missed", {}, Origin=url)["id"]
        empty = get(f"{url}/v1/report")
        assert empty["delay_ms"] is None and empty["synthetic"] is None
        assert "not enough reviews" in to_markdown(empty)
    finally:
        head.stop()


def test_wake_list_goes_only_to_the_laptop_that_owns_the_next_camera(tmp_path):
    head = BackgroundHead(demo_topology(), TOKEN)
    url = head.start()
    workers = [
        synthetic_worker(node, camera, [], start=time.monotonic(), head_url=url,
                         join_token=TOKEN, data_dir=tmp_path,
                         pace=PaceConfig(idle_fps=1, active_fps=4))
        for node, camera in (("laptop-a", "phone-1"), ("laptop-b", "phone-2"))
    ]
    try:
        for worker in workers:
            worker.start()
        assert wait_for(lambda: all(w.head_reachable for w in workers), 10)
        now = now_ms()
        event = TrackEvent(event_id=uuid4(), node_id="laptop-a", camera_id="phone-1",
                           timestamp_ms=now, local_track_id="1", label="person",
                           bbox=(0.8, 0.4, 0.9, 0.6), synthetic=True)
        hint = HandoverHint(
            hint_id=uuid4(), target_camera_id="phone-2", confidence=0.9,
            source_track=SourceTrack(node_id="laptop-a", camera_id="phone-1", local_track_id="1"),
            estimated_arrival_ms=now + 2_000, expires_at_ms=now + 3_000)
        head.view._arrivals.expect(hint, event)
        assert head.view.wake_list("laptop-a", now) == []
        (wake,) = head.view.wake_list("laptop-b", now)
        assert wake["camera_id"] == "phone-2" and wake["until_ms"] > now
    finally:
        for worker in workers:
            worker.stop()
        head.stop()


def test_a_clip_closes_at_its_end_instead_of_reconnecting():
    frames = iter([(True, SimpleNamespace(ndim=3, shape=(4, 4, 3))), (False, None)])
    capture = SimpleNamespace(
        isOpened=lambda: True, read=lambda: next(frames), release=lambda: None)
    source = NewestFrameSource("clip", "c", open_capture=lambda _: capture, reconnect=False)
    assert wait_for(lambda: source.stats().status == "closed", 3)
    assert source.stats().reconnects == 0
    source.close()


def test_site_plan_is_optional_and_validated():
    edges = '"edges": []'
    assert SiteFile.load("{%s}" % edges)[1].camera_name("phone-1") == "phone-1"
    place = '{"camera_id": "a", "name": "Hall", "x": 1, "y": 1}'
    with pytest.raises(ValueError):
        SiteFile.load('{%s, "site": {"cameras": [%s, %s]}}' % (edges, place, place))


def test_spread_reports_nothing_when_nothing_was_measured():
    assert spread([None, None]) is None
    assert spread(range(1, 101)) == {"samples": 100, "median": 50.5, "p95": 95}


def test_checks_explain_each_problem():
    assert not checks.check_python((3, 10, 4)).ok
    assert "cv2" in checks.check_packages(("cv2",), "install", find=lambda _: None).detail
    assert not checks.check_tokens(("A",), {"A": "short"}).ok
    assert not checks.check_head("http://127.0.0.1:9").ok

    def refuse(*_):
        raise ValueError("stream must be an http, https or rtsp URL")

    lines = []
    results = [checks.check_python((3, 13, 0)), checks.check_camera("p", "ftp://x", refuse)]
    assert not checks.show(results, lines.append)
    assert lines[0].startswith("[OK]") and lines[1].startswith("[FIX]")

    head = BackgroundHead(demo_topology(), TOKEN)
    try:
        assert checks.check_head(head.start()).ok
        assert not checks.check_port(head.port).ok
    finally:
        head.stop()
