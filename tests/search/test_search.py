from threading import Thread
from urllib.error import HTTPError
from uuid import uuid4

import pytest

from orbit_edge.handover.models import TrackEvent
from orbit_edge.search import SearchQuery, SightingIndex, ask, parse_phrase
from orbit_edge.search.colour import dominant_colour
from orbit_edge.search.http import create_search_server, http_fetch

NOW = 1_800_000_000_000


def seen(node, track, at, label="backpack", camera=None):
    return TrackEvent(
        event_id=uuid4(), node_id=node, camera_id=camera or f"{node}-cam", timestamp_ms=at,
        local_track_id=track, label=label, bbox=(0.1, 0.1, 0.2, 0.3), synthetic=True,
    )


def query(**changes):
    return SearchQuery(**{"since_ms": NOW - 600_000, "until_ms": NOW, **changes})


def test_phrase_understands_object_colour_and_time():
    parsed = parse_phrase("Where is the RED bag in last 5 minutes near canteen", NOW)
    assert parsed.query.labels == ("backpack", "handbag", "suitcase")
    assert parsed.query.colour == "red"
    assert parsed.query.since_ms == NOW - 300_000
    assert parsed.ignored == ("near", "canteen")


def test_phrase_handles_plurals_buses_and_the_last_hour():
    assert parse_phrase("cars last hour", NOW).query.since_ms == NOW - 3_600_000
    assert parse_phrase("bus", NOW).query.labels == ("bus",)


@pytest.mark.parametrize("text", ["", "hello there", "red blue car", "car last 0 minutes"])
def test_phrase_rejects_what_it_cannot_answer(text):
    with pytest.raises(ValueError):
        parse_phrase(text, NOW)


def test_index_keeps_one_row_per_track_and_fills_colour_later():
    index = SightingIndex()
    index.record(seen("a", "1", NOW - 5_000))
    index.record(seen("a", "1", NOW - 1_000), "red")
    (row,) = index.search(query(colour="red"))
    assert (row.first_seen_ms, row.last_seen_ms) == (NOW - 5_000, NOW - 1_000)
    assert index.search(query(labels=("car",))) == []
    assert index.search(query(since_ms=NOW - 500)) == []


def test_index_is_bounded_and_survives_restart(tmp_path):
    path = tmp_path / "sightings.sqlite"
    index = SightingIndex(path, max_rows=2)
    for number in range(4):
        index.record(seen("a", str(number), NOW - 10_000 + number))
    index.close()
    again = SightingIndex(path, max_rows=10)
    again.record(seen("a", "3", NOW))
    assert [row.local_track_id for row in again.search(query())] == ["3", "3", "2"]
    again.close()


def test_question_travels_over_http_and_missing_laptop_is_reported():
    servers, nodes = [], {"c": None, "d": "http://127.0.0.1:9"}
    try:
        for node, at in (("a", NOW - 9_000), ("b", NOW - 2_000)):
            index = SightingIndex()
            index.record(seen(node, "1", at), "red")
            server = create_search_server("127.0.0.1", 0, "secret", index)
            Thread(target=server.serve_forever, daemon=True).start()
            servers.append(server)
            nodes[node] = f"http://127.0.0.1:{server.server_port}"
        result = ask(query(colour="red"), nodes, http_fetch("secret"))
        assert [row.node_id for row in result.sightings] == ["b", "a"]
        assert result.answered == ("a", "b")
        assert result.unavailable == ("c", "d")
        assert not result.complete and result.answer_bytes > 0
        with pytest.raises(HTTPError) as denied:
            http_fetch("wrong")(nodes["a"], query())
        assert denied.value.code == 401
    finally:
        for server in servers:
            server.shutdown()
            server.server_close()


def test_node_cannot_answer_for_another():
    foreign = SightingIndex()
    foreign.record(seen("b", "1", NOW))
    result = ask(query(), {"a": "x"}, lambda _, q: foreign.search(q))
    assert result.sightings == () and result.unavailable == ("a",)


@pytest.mark.parametrize(
    ("bgr", "name"),
    [((0, 0, 220), "red"), ((210, 40, 20), "blue"), ((30, 180, 30), "green"),
     ((10, 10, 10), "black"), ((245, 245, 245), "white"), ((120, 120, 120), "grey")],
)
def test_dominant_colour(bgr, name):
    numpy = pytest.importorskip("numpy")
    image = numpy.zeros((60, 60, 3), dtype="uint8")
    image[10:50, 10:50] = bgr
    assert dominant_colour(image, (10, 10, 50, 50), "backpack") == name


def test_mixed_colours_return_none():
    numpy = pytest.importorskip("numpy")
    image = numpy.zeros((60, 60, 3), dtype="uint8")
    for row, colour in enumerate([(0, 0, 220), (210, 40, 20), (30, 180, 30)]):
        image[row::3] = colour
    assert dominant_colour(image, (0, 0, 60, 60), "backpack") is None
