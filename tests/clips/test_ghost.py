"""Ghost View sends body points and never a picture."""

import json

import pytest

pytest.importorskip("numpy")

from orbit_edge.clips import Box, ClipStore, Grant, write_grant
from orbit_edge.clips.ghost import POINTS, Figure, GhostMaker, WalkingPose, overlap
from orbit_edge.clips.http import ClipRoutes
from orbit_edge.clips.store import Picture

TOKEN = "join-token-for-tests"
NOW = 1_800_000_000_000
LEFT = Box("1", "person", "red", (0.1, 0.1, 0.3, 0.9))
RIGHT = Box("2", "person", "blue", (0.6, 0.1, 0.8, 0.9))
BAG = Box("3", "backpack", None, (0.4, 0.7, 0.5, 0.9))


class FixedPose:
    def __init__(self, *edges):
        self.calls = 0
        self._edges = edges

    def estimate(self, picture):
        self.calls += 1
        return [Figure(edges, ((-0.01, 0.5), None) + ((0.2, 0.2),) * (POINTS - 2))
                for edges in self._edges]


def pixels():
    import numpy as np

    return np.zeros((180, 320, 3), dtype="uint8")


def routes_with(pose, *boxes):
    clips = ClipStore(encode=lambda image, width: b"JPEGDATA" * 50, synthetic=True)
    clips.add("phone-1", NOW, pixels(), boxes)
    return clips, ClipRoutes(clips, TOKEN, lambda: NOW, GhostMaker(pose) if pose else None)


def link(kind):
    return write_grant(TOKEN, Grant(kind, "phone-1", 0, 0, NOW + 1_000))


def test_figures_take_the_identity_of_the_person_they_cover():
    pose = FixedPose((0.58, 0.1, 0.8, 0.9), (0.0, 0.0, 0.05, 0.1))
    view = GhostMaker(pose).describe("phone-1", Picture(NOW, b"", (LEFT, RIGHT, BAG)))
    assert [(f["track_id"], f["colour"]) for f in view["figures"]] == [("2", "blue"), (None, None)]
    assert [outline["track_id"] for outline in view["outlines"]] == ["1", "3"]
    assert view["figures"][0]["points"][:2] == [[0.0, 0.5], None]


def test_two_figures_never_share_one_person():
    pose = FixedPose(LEFT.edges, (0.12, 0.1, 0.3, 0.9))
    view = GhostMaker(pose).describe("phone-1", Picture(NOW, b"", (LEFT,)))
    assert [figure["track_id"] for figure in view["figures"]] == ["1", None]
    assert overlap(LEFT.edges, RIGHT.edges) == 0


def test_the_pose_model_waits_its_turn_and_rests_so_detection_goes_on():
    now = [0.0]
    turns = []

    class Turn:
        def __enter__(self):
            turns.append("taken")

        def __exit__(self, *_):
            turns.append("given back")

    class SlowPose(FixedPose):
        def estimate(self, picture):
            assert turns[-1] == "taken"
            now[0] += 0.1
            return super().estimate(picture)

    pose = SlowPose(LEFT.edges)
    ghost = GhostMaker(pose, Turn(), clock=lambda: now[0])
    first = ghost.describe("phone-1", Picture(NOW, b"", (LEFT,)))
    now[0] += 0.15
    assert ghost.describe("phone-1", Picture(NOW + 200, b"", (LEFT,))) is first
    now[0] += 0.1
    assert ghost.describe("phone-1", Picture(NOW + 400, b"", (LEFT,)))["at_ms"] == NOW + 400
    assert pose.calls == 2 and turns == ["taken", "given back"] * 2


def test_a_busy_detector_still_lets_a_waiting_viewer_in():
    import time
    from threading import Event, Thread

    from orbit_edge.live.turns import Turns

    turns, stop, served = Turns(), Event(), Event()

    def detector():
        while not stop.is_set():
            with turns:
                time.sleep(0.02)

    def viewer():
        for _ in range(3):
            with turns:
                pass
        served.set()

    threads = [Thread(target=detector, daemon=True), Thread(target=viewer, daemon=True)]
    try:
        for thread in threads:
            thread.start()
        assert served.wait(2)
        with pytest.raises(RuntimeError):
            with turns:
                raise RuntimeError("a failed picture gives the turn back")
        with turns:
            pass
    finally:
        stop.set()
        for thread in threads:
            thread.join(2)


def test_a_person_with_hardly_any_visible_points_becomes_an_outline():
    class Hidden:
        def estimate(self, picture):
            return [Figure(LEFT.edges, ((0.2, 0.2),) * 2 + (None,) * (POINTS - 2))]

    view = GhostMaker(Hidden()).describe("phone-1", Picture(NOW, b"", (LEFT,)))
    assert view["figures"] == [] and view["outlines"][0]["track_id"] == "1"


def test_a_ghost_link_returns_numbers_and_cannot_open_the_picture():
    pose = FixedPose(LEFT.edges)
    clips, routes = routes_with(pose, LEFT)
    for _ in range(2):
        answer = routes.get(f"/v1/clips/ghost?{link('ghost')}")
    assert answer.status == 200 and answer.content_type == "application/json"
    view = json.loads(answer.body)
    assert b"JPEG" not in answer.body and view["synthetic"] is True
    assert view["aspect"] == pytest.approx(320 / 180, abs=0.001)
    assert pose.calls == 1, "one picture is worked out once"
    for path in ("picture", "index"):
        assert routes.get(f"/v1/clips/{path}?{link('ghost')}&at={NOW}").status == 403
    assert routes.get(f"/v1/clips/ghost?{link('live')}").status == 403
    assert clips.sent_bytes == 2 * len(answer.body)


def test_an_unchanged_picture_is_not_sent_again():
    clips, routes = routes_with(FixedPose(LEFT.edges), LEFT)
    for path, kind in (("ghost", "ghost"), ("picture", "live")):
        again = routes.get(f"/v1/clips/{path}?{link(kind)}&after={NOW}")
        assert (again.status, again.body) == (204, b"")
        assert routes.get(f"/v1/clips/{path}?{link(kind)}&after={NOW - 1}").status == 200


def test_a_laptop_without_a_pose_model_says_so():
    _, routes = routes_with(None, LEFT)
    answer = routes.get(f"/v1/clips/ghost?{link('ghost')}")
    assert answer.status == 501 and b"pose model" in answer.body


def test_generated_walkers_have_every_point_inside_the_picture():
    (figure,) = WalkingPose().estimate(Picture(NOW, b"", (LEFT, BAG)))
    assert len(figure.points) == POINTS
    assert all(0 <= x <= 1 and 0 <= y <= 1 for x, y in figure.points)


def test_each_small_person_is_enlarged_and_their_points_return_to_the_right_place():
    import numpy as np

    cv2 = pytest.importorskip("cv2")
    from types import SimpleNamespace

    from orbit_edge.clips.ghost import YoloPose

    small = [Box(str(n), "person", None, (0.1 + n * 0.2, 0.4, 0.14 + n * 0.2, 0.55)) for n in range(4)]
    scene = np.zeros((480, 640, 3), dtype="uint8")
    for box in small:
        x1, y1, x2, y2 = (int(e * s) for e, s in zip(box.edges, (640, 480, 640, 480), strict=True))
        scene[y1:y2, x1:x2] = 255

    class FindsWhiteBlocks:
        """Stands in for the model: every white block is a person with all points at its centre."""

        def predict(self, sheet, **options):
            mask = (sheet.min(axis=2) > 200).astype("uint8")
            _, _, stats, centres = cv2.connectedComponentsWithStats(mask)
            rows = [(s, c) for s, c in zip(stats[1:], centres[1:], strict=True) if s[4] > 100]
            self.heights = [int(s[3]) for s, _ in rows]
            assert options["imgsz"] % 32 == 0
            return [SimpleNamespace(
                boxes=SimpleNamespace(xyxy=np.array([[s[0], s[1], s[0] + s[2], s[1] + s[3]]
                                                     for s, _ in rows], dtype=float)),
                keypoints=SimpleNamespace(xy=np.array([[c] * POINTS for _, c in rows]),
                                          conf=np.full((len(rows), POINTS), 0.9)))]

    pose = YoloPose.__new__(YoloPose)
    pose._model, pose._confidence, pose._point = FindsWhiteBlocks(), 0.35, 0.4
    jpeg = cv2.imencode(".jpg", scene)[1].tobytes()
    figures = pose.estimate(Picture(NOW, jpeg, (*small, BAG)))
    assert len(figures) == 4 and min(pose._model.heights) > 100
    for box, figure in zip(small, sorted(figures, key=lambda f: f.edges), strict=True):
        x, y = figure.points[0]
        assert x == pytest.approx((box.edges[0] + box.edges[2]) / 2, abs=0.01)
        assert y == pytest.approx((box.edges[1] + box.edges[3]) / 2, abs=0.01)
    assert pose.estimate(Picture(NOW, jpeg, (BAG,))) == []
