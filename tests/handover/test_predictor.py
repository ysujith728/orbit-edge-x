from uuid import uuid4

import pytest
from pydantic import ValidationError

from orbit_edge.handover import CameraEdge, HandoverHint, HandoverPredictor, Topology, TrackEvent
from orbit_edge.handover.fixtures import (
    RIGHT_ZONE,
    edge,
    evaluate_fixture,
    example_topology,
    track_event,
)


class Clock:
    now = 0

    def predictor(self, topology=None, **kwargs):
        return HandoverPredictor(
            topology or example_topology(), clock_ms=lambda: self.now, **kwargs
        )

    def consume(self, predictor, camera, track, timestamp, center):
        self.now = timestamp
        return predictor.consume(track_event(camera, track, timestamp, center))


def test_a_to_b_handover_contract_and_expiry():
    clock = Clock()
    predictor = clock.predictor()
    assert clock.consume(predictor, "A", "object", 0, (0.65, 0.45)).status == "tracking"
    result = clock.consume(predictor, "A", "object", 1_000, (0.85, 0.45))
    assert result.status == "hint"
    hint = result.hint
    assert hint.target_camera_id == "B"
    assert hint.source_track.camera_id == "A"
    assert hint.source_track.local_track_id == "object"
    assert hint.confidence == pytest.approx(1.0)
    assert hint.estimated_arrival_ms == 3_500
    assert hint.expires_at_ms == 6_000
    assert predictor.active_hints(5_999) == (hint,)
    assert predictor.active_hints(6_000) == ()


def test_downward_motion_selects_c():
    clock = Clock()
    predictor = clock.predictor()
    clock.consume(predictor, "A", "object", 0, (0.45, 0.65))
    assert clock.consume(predictor, "A", "object", 1_000, (0.45, 0.85)).hint.target_camera_id == "C"


def test_unmapped_camera_and_motion_away_from_exit():
    clock = Clock()
    predictor = clock.predictor()
    assert clock.consume(predictor, "Z", "object", 0, (0.65, 0.45)).status == "no_route"
    clock.consume(predictor, "A", "object", 1_000, (0.85, 0.45))
    assert clock.consume(predictor, "A", "object", 2_000, (0.65, 0.45)).hint is None


def test_ambiguous_routes_abstain_and_history_ranks_candidates():
    topology = Topology(edges=(
        edge("A", "B", RIGHT_ZONE, "right", 1),
        edge("A", "C", RIGHT_ZONE, "right", 1),
    ))
    clock = Clock()
    predictor = clock.predictor(topology)
    clock.consume(predictor, "A", "object", 0, (0.65, 0.45))
    result = clock.consume(predictor, "A", "object", 1_000, (0.85, 0.45))
    assert result.status == "ambiguous"
    assert result.hint is None
    assert result.candidates[0].score == result.candidates[1].score
    varied = Topology(edges=(
        edge("A", "B", RIGHT_ZONE, "right", 1),
        edge("A", "C", RIGHT_ZONE, "right", 10),
    ))
    other = clock.predictor(varied)
    clock.consume(other, "A", "object", 0, (0.65, 0.45))
    ranked = clock.consume(other, "A", "object", 1_000, (0.85, 0.45))
    assert ranked.candidates[0].camera_id == "C"
    assert ranked.candidates[0].score > ranked.candidates[1].score


def test_speed_uses_transit_range_and_tracks_scope_separately():
    clock = Clock()
    predictor = clock.predictor()
    clock.consume(predictor, "A", "same-id", 0, (0.65, 0.45))
    clock.consume(predictor, "B", "same-id", 0, (0.65, 0.45))
    # Very fast motion predicts the lower transit bound.
    result = clock.consume(predictor, "A", "same-id", 100, (0.85, 0.45))
    assert result.candidates[0].estimated_arrival_ms == 1_100
    assert result.hint.target_camera_id == "B"
    result2 = clock.consume(predictor, "B", "same-id", 1_000, (0.85, 0.45))
    assert result2.hint.target_camera_id == "D"


def test_duplicate_and_out_of_order_events_do_not_emit_new_hints():
    clock = Clock()
    predictor = clock.predictor()
    clock.consume(predictor, "A", "object", 0, (0.65, 0.45))
    event = track_event("A", "object", 1_000, (0.85, 0.45))
    clock.now = 1_000
    first = predictor.consume(event)
    assert first.hint
    assert predictor.consume(event).status == "duplicate"
    old = track_event("A", "object", 500, (0.70, 0.45))
    assert predictor.consume(old).status == "stale"
    assert len(predictor.active_hints()) == 1
    clock.consume(predictor, "A", "object", 2_000, (0.65, 0.45))
    assert clock.consume(predictor, "A", "object", 3_000, (0.85, 0.45)).status == "duplicate"


def test_late_crossing_expires_without_publishing():
    clock = Clock()
    predictor = clock.predictor()
    clock.consume(predictor, "A", "object", 0, (0.65, 0.45))
    clock.now = 6_000
    result = predictor.consume(track_event("A", "object", 1_000, (0.85, 0.45)))
    assert result.status == "expired"
    assert predictor.active_hints() == ()


def test_expired_preferred_route_does_not_suppress_valid_alternative():
    short = edge("A", "B", RIGHT_ZONE, "right", 50)
    long = CameraEdge(source_camera_id="A", target_camera_id="C", exit_zone=RIGHT_ZONE,
                      direction="right", transit_min_ms=5_000, transit_max_ms=10_000)
    clock = Clock()
    predictor = clock.predictor(Topology(edges=(short, long)))
    clock.consume(predictor, "A", "object", 0, (0.65, 0.45))
    clock.now = 6_000
    result = predictor.consume(track_event("A", "object", 1_000, (0.85, 0.45)))
    assert result.status == "hint"
    assert result.hint.target_camera_id == "C"
    assert result.hint.estimated_arrival_ms == 8_500
    assert [item.camera_id for item in result.candidates] == ["C"]


def test_opposing_route_history_does_not_reduce_eligible_confidence():
    topology = Topology(edges=(
        edge("A", "B", RIGHT_ZONE, "right", 0),
        edge("A", "C", RIGHT_ZONE, "left", 100),
    ))
    clock = Clock()
    predictor = clock.predictor(topology)
    clock.consume(predictor, "A", "object", 0, (0.65, 0.45))
    result = clock.consume(predictor, "A", "object", 1_000, (0.85, 0.45))
    assert result.hint.target_camera_id == "B"
    assert result.hint.confidence == pytest.approx(1.0)


def test_invalid_hint_target_or_arrival_rejected():
    clock = Clock()
    predictor = clock.predictor()
    clock.consume(predictor, "A", "object", 0, (0.65, 0.45))
    hint = clock.consume(predictor, "A", "object", 1_000, (0.85, 0.45)).hint
    payload = hint.model_dump(mode="json")
    with pytest.raises(ValidationError):
        HandoverHint.model_validate({**payload, "target_camera_id": "A"})
    with pytest.raises(ValidationError):
        HandoverHint.model_validate({**payload, "estimated_arrival_ms": hint.expires_at_ms + 1})


def test_far_future_and_old_events_are_stale():
    clock = Clock()
    predictor = clock.predictor()
    clock.now = 20_000
    assert predictor.consume(track_event("A", "object", 0, (0.65, 0.45))).status == "stale"
    assert predictor.consume(track_event("A", "object", 23_000, (0.85, 0.45))).status == "stale"


@pytest.mark.parametrize("overrides", [
    {"schema_version": 2},
    {"bbox": [0.8, 0.8, 0.1, 0.1]},
    {"bbox": [0.1, 0.1, 1.5, 0.9]},
    {"bbox": ["0.1", 0.1, 0.5, 0.9]},
    {"timestamp_ms": -1},
    {"synthetic": "true"},
])
def test_invalid_event_contract(overrides):
    payload = track_event("A", "object", 0, (0.65, 0.45)).model_dump(mode="json")
    payload["event_id"] = str(uuid4())
    with pytest.raises(ValidationError):
        TrackEvent.model_validate({**payload, **overrides})


def test_duplicate_topology_edge_rejected():
    route = edge("A", "B", RIGHT_ZONE, "right")
    with pytest.raises(ValidationError):
        Topology(edges=(route, route))


def test_labeled_fixture_top1_and_abstention():
    report = evaluate_fixture()
    assert report["journeys"] == 5
    assert report["correct"] == 4
    assert report["predictions"] == 4
    assert report["abstained"] == 1
    assert report["top1_accuracy"] == pytest.approx(0.8)
    assert report["coverage"] == pytest.approx(0.8)
