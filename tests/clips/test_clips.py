"""Pictures stay on their laptop, expire, and open only with a signed link."""

import json
import time
from threading import Thread
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import urlopen

import pytest

np = pytest.importorskip("numpy")

from orbit_edge.clips import Box, ClipStore, Grant, GrantError, read_grant, write_grant
from orbit_edge.clips.http import ClipRoutes
from orbit_edge.search import SightingIndex
from orbit_edge.search.http import create_search_server

TOKEN = "join-token-for-tests"
NOW = 1_800_000_000_000
PERSON = (Box("1", "person", "red", (0.1, 0.2, 0.3, 0.9)),)
PIXELS = np.zeros((120, 160, 3), dtype="uint8")


def store(**options):
    return ClipStore(**{"encode": lambda pixels, width: b"x" * 100, **options})


def clip(since=NOW - 5_000, until=NOW, expires=NOW + 1_000, camera="phone-1", kind="clip"):
    return Grant(kind, camera, since, until, expires)


def test_only_pictures_with_something_in_them_are_kept():
    clips = store()
    clips.add("phone-1", NOW - 200, PIXELS)
    clips.add("phone-1", NOW - 100, PIXELS, PERSON)
    assert [p.at_ms for p in clips.between("phone-1", 0, NOW, NOW)] == [NOW - 100]
    clips.add("phone-1", NOW, PIXELS)
    assert clips.newest("phone-1", NOW).at_ms == NOW
    assert clips.newest("phone-1", NOW + 6_000) is None
    assert clips.newest("phone-9", NOW) is None


def test_pictures_expire_even_when_the_camera_goes_quiet():
    clips = store(keep_ms=1_000)
    clips.add("phone-1", NOW, PIXELS, PERSON)
    assert clips.between("phone-1", 0, NOW + 9_000, NOW + 1_001) == []
    assert clips.size_bytes == 0


def test_the_oldest_pictures_go_first_when_memory_is_full():
    clips = store(max_bytes=250)
    for step, camera in enumerate(("phone-1", "phone-2", "phone-1")):
        clips.add(camera, NOW + step, PIXELS, PERSON)
    assert clips.size_bytes == 200
    assert clips.between("phone-1", 0, NOW + 9, NOW + 9)[0].at_ms == NOW + 2
    assert len(clips.between("phone-2", 0, NOW + 9, NOW + 9)) == 1


def test_a_changed_or_old_link_is_refused():
    query = write_grant(TOKEN, clip())
    grant, extra = read_grant(TOKEN, f"{query}&at=5", NOW)
    assert grant == clip() and extra == {"at": "5"}
    for bad in (query.replace("phone-1", "phone-2"), query[:-1], "", f"{query}&camera=phone-2"):
        with pytest.raises(GrantError):
            read_grant(TOKEN, bad, NOW)
    with pytest.raises(GrantError, match="expired"):
        read_grant(TOKEN, query, NOW + 1_001)
    with pytest.raises(GrantError):
        read_grant("another-token", query, NOW)
    with pytest.raises(ValueError):
        write_grant(TOKEN, clip(since=NOW - 90_000))


def test_a_link_opens_only_its_own_camera_and_time():
    clips = store(synthetic=True)
    for at in (NOW - 9_000, NOW - 4_000, NOW - 1_000):
        clips.add("phone-1", at, PIXELS, PERSON)
    routes = ClipRoutes(clips, TOKEN, lambda: NOW)
    query = write_grant(TOKEN, clip())
    index = json.loads(routes.get(f"/v1/clips/index?{query}").body)
    assert index["at_ms"] == [NOW - 4_000, NOW - 1_000] and index["synthetic"] is True
    # Asking for an earlier time cannot reach outside the signed window.
    early = routes.get(f"/v1/clips/picture?{query}&at={NOW - 9_000}")
    assert early.headers["X-Orbit-At"] == str(NOW - 4_000)
    assert json.loads(early.headers["X-Orbit-Boxes"])[0]["label"] == "person"
    assert routes.get(f"/v1/clips/picture?{query}").status == 400
    other = write_grant(TOKEN, clip(camera="phone-2"))
    assert routes.get(f"/v1/clips/picture?{other}&at={NOW}").status == 404
    assert routes.get("/v1/clips/index").status == 403
    assert clips.sent_bytes == 100


def test_the_laptop_serves_pictures_and_can_have_video_turned_off():
    clips = store()
    clips.add("phone-1", NOW, PIXELS, PERSON)
    live = write_grant(TOKEN, clip(since=0, until=0, kind="live"))
    for routes, status in ((ClipRoutes(clips, TOKEN, lambda: NOW), 200), (None, 404)):
        server = create_search_server("127.0.0.1", 0, TOKEN, SightingIndex(), routes)
        Thread(target=server.serve_forever, daemon=True).start()
        url = f"http://127.0.0.1:{server.server_port}/v1/clips/picture?{live}"
        try:
            if status == 200:
                with urlopen(url, timeout=5) as reply:
                    assert reply.read() == b"x" * 100
                    assert reply.headers["Access-Control-Allow-Origin"] == "*"
            else:
                with pytest.raises(HTTPError) as refused:
                    urlopen(url, timeout=5)
                assert refused.value.code == status
        finally:
            server.shutdown()
            server.server_close()


def test_phone_over_the_network_to_search_to_clip_without_the_head_carrying_video(tmp_path):
    """A phone stream, a laptop, the Head and a viewer, over real local HTTP."""
    cv2 = pytest.importorskip("cv2")
    pytest.importorskip("aiohttp")
    from orbit_edge.clips.ghost import WalkingPose
    from orbit_edge.live.demo import demo_site, demo_topology, wait_for
    from orbit_edge.live.head import BackgroundHead, now_ms
    from orbit_edge.live.sources import BlockDetector
    from orbit_edge.live.worker import EdgeWorker
    from src.edge_ai.fake_phone import create_fake_phone
    from src.edge_ai.phone_stream import PhoneStreamSource

    scene = np.zeros((240, 320, 3), dtype="uint8")
    scene[60:200, 100:160] = (0, 0, 220)
    picture = cv2.imencode(".jpg", scene)[1].tobytes()
    phone = create_fake_phone(lambda: picture, port=0, fps=10)
    Thread(target=phone.serve_forever, daemon=True).start()
    head = BackgroundHead(demo_topology(), TOKEN, site=demo_site())
    url = head.start()
    worker = EdgeWorker(
        node_id="laptop-a", head_url=url, join_token=TOKEN, node_token="node-token-for-tests",
        cameras={"phone-1": (PhoneStreamSource(
            f"http://127.0.0.1:{phone.server_port}/video", "phone-1"), "network")},
        detector=BlockDetector(), model="block-fixture", data_dir=tmp_path,
        synthetic=True, clips=ClipStore(synthetic=True), pose=WalkingPose(),
    )

    def get(path, **query):
        with urlopen(f"{url}{path}?{urlencode(query)}", timeout=5) as reply:
            return json.load(reply)

    try:
        worker.start()
        assert wait_for(lambda: worker.head_reachable, 10)
        assert wait_for(lambda: get("/v1/ask", q="red person")["sightings"], 10)
        time.sleep(0.5)
        seen = get("/v1/ask", q="red person")["sightings"][0]
        link = get("/v1/clips/link", camera=seen["camera_id"],
                   since=seen["first_seen_ms"], until=seen["last_seen_ms"])
        assert link["node_id"] == "laptop-a"
        assert link["picture_url"].startswith(worker.endpoint) and TOKEN not in json.dumps(link)
        with urlopen(link["index_url"], timeout=5) as reply:
            times = json.load(reply)["at_ms"]
        assert len(times) >= 2
        with urlopen(f"{link['picture_url']}&at={times[0]}", timeout=5) as reply:
            shown = cv2.imdecode(np.frombuffer(reply.read(), "uint8"), cv2.IMREAD_COLOR)
            assert json.loads(reply.headers["X-Orbit-Boxes"])[0]["colour"] == "red"
        assert shown.shape == (240, 320, 3) and shown[130, 130, 2] > 180
        ghost = get("/v1/clips/link", camera="phone-1", live="ghost")
        assert ghost["picture_url"] is None
        with urlopen(ghost["ghost_url"], timeout=5) as reply:
            (figure,) = json.load(reply)["figures"]
        assert figure["colour"] == "red" and len(figure["points"]) == 17
        assert wait_for(lambda: head.view.report(now_ms())["totals"]["video_bytes"] > 0, 10)
        with pytest.raises(HTTPError) as unknown:
            get("/v1/clips/link", camera="phone-9", live="video")
        assert unknown.value.code == 400
    finally:
        worker.stop()
        head.stop()
        phone.shutdown()
        phone.server_close()
    assert worker.clips.size_bytes == 0
