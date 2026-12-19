"""Rank adjacent cameras on a directed exit-zone crossing."""

from collections import OrderedDict
from collections.abc import Callable
from dataclasses import dataclass
import math
import time
from uuid import NAMESPACE_URL, UUID, uuid5

from .models import CameraEdge, HandoverHint, SourceTrack, Topology, TrackEvent


@dataclass(frozen=True)
class Candidate:
    camera_id: str
    score: float
    estimated_arrival_ms: int
    expires_at_ms: int


@dataclass(frozen=True)
class Prediction:
    status: str
    hint: HandoverHint | None = None
    candidates: tuple[Candidate, ...] = ()


class HandoverPredictor:
    """State is local and bounded. An integration adapter serializes event delivery."""

    def __init__(
        self,
        topology: Topology,
        *,
        clock_ms: Callable[[], int] = lambda: time.time_ns() // 1_000_000,
        max_event_age_ms: int = 10_000,
        max_future_skew_ms: int = 2_000,
        expiry_grace_ms: int = 1_000,
        track_limit: int = 1_024,
        event_limit: int = 4_096,
        confidence_threshold: float = 0.60,
        ambiguity_margin: float = 0.10,
    ):
        if min(max_event_age_ms, track_limit, event_limit) <= 0:
            raise ValueError("event age and state limits must be positive")
        if min(max_future_skew_ms, expiry_grace_ms) < 0:
            raise ValueError("skew and grace must be nonnegative")
        if not 0 < confidence_threshold <= 1 or not 0 <= ambiguity_margin <= 1:
            raise ValueError("invalid confidence settings")
        self._routes: dict[str, list[CameraEdge]] = {}
        for edge in topology.edges:
            self._routes.setdefault(edge.source_camera_id, []).append(edge)
        self._clock_ms = clock_ms
        self._max_event_age_ms = max_event_age_ms
        self._max_future_skew_ms = max_future_skew_ms
        self._expiry_grace_ms = expiry_grace_ms
        self._track_limit = track_limit
        self._event_limit = event_limit
        self._confidence_threshold = confidence_threshold
        self._ambiguity_margin = ambiguity_margin
        self._tracks: OrderedDict[tuple[str, str, str], TrackEvent] = OrderedDict()
        self._seen: OrderedDict[UUID, None] = OrderedDict()
        self._hints: dict[tuple[str, str, str], HandoverHint] = {}

    def _prune(self, now_ms: int) -> None:
        expired = [key for key, hint in self._hints.items() if hint.expires_at_ms <= now_ms]
        for key in expired:
            del self._hints[key]
        old_tracks = [
            key for key, event in self._tracks.items()
            if now_ms - event.timestamp_ms > self._max_event_age_ms
        ]
        for key in old_tracks:
            del self._tracks[key]

    def active_hints(self, now_ms: int | None = None) -> tuple[HandoverHint, ...]:
        self._prune(self._clock_ms() if now_ms is None else now_ms)
        return tuple(self._hints[key] for key in sorted(self._hints))

    def _remember(self, event: TrackEvent) -> None:
        self._seen[event.event_id] = None
        if len(self._seen) > self._event_limit:
            self._seen.popitem(last=False)
        self._tracks[event.track_key] = event
        self._tracks.move_to_end(event.track_key)
        if len(self._tracks) > self._track_limit:
            self._tracks.popitem(last=False)

    def _rank(
        self, edges: list[CameraEdge], previous: TrackEvent, event: TrackEvent, now_ms: int
    ) -> tuple[Candidate, ...]:
        old_x, old_y = previous.center
        x, y = event.center
        dx, dy = x - old_x, y - old_y
        distance = math.hypot(dx, dy)
        if distance < 1e-6:
            return ()
        speed = distance / ((event.timestamp_ms - previous.timestamp_ms) / 1000)
        eligible: list[tuple[CameraEdge, float, int]] = []
        for edge in edges:
            if not edge.exit_zone.contains(event.center) or edge.exit_zone.contains(previous.center):
                continue
            direction_x, direction_y = edge.direction.vector()
            alignment = (dx * direction_x + dy * direction_y) / distance
            if alignment <= 0:
                continue
            expiry = event.timestamp_ms + edge.transit_max_ms + self._expiry_grace_ms
            eligible.append((edge, alignment, expiry))
        viable = [route for route in eligible if route[2] > now_ms]
        # Retain expired candidates only when every direction-compatible route has expired.
        routes = viable or eligible
        total_history = sum(edge.transition_count + 1 for edge, _, _ in routes)
        candidates = []
        for edge, alignment, expiry in routes:
            nominal_ms = (edge.transit_min_ms + edge.transit_max_ms) / 2
            raw_travel = nominal_ms * edge.reference_speed / speed
            travel_ms = min(max(raw_travel, edge.transit_min_ms), edge.transit_max_ms)
            timing = min(raw_travel, travel_ms) / max(raw_travel, travel_ms)
            prior = (edge.transition_count + 1) / total_history
            score = 0.55 * alignment + 0.25 * timing + 0.20 * prior
            candidates.append(Candidate(
                camera_id=edge.target_camera_id,
                score=round(score, 6),
                estimated_arrival_ms=event.timestamp_ms + round(travel_ms),
                expires_at_ms=expiry,
            ))
        return tuple(sorted(candidates, key=lambda candidate: (-candidate.score, candidate.camera_id)))

    def consume(self, event: TrackEvent) -> Prediction:
        now_ms = self._clock_ms()
        self._prune(now_ms)
        if event.event_id in self._seen:
            return Prediction("duplicate")
        if (
            now_ms - event.timestamp_ms > self._max_event_age_ms
            or event.timestamp_ms - now_ms > self._max_future_skew_ms
        ):
            return Prediction("stale")
        previous = self._tracks.get(event.track_key)
        if previous is not None and event.timestamp_ms <= previous.timestamp_ms:
            return Prediction("stale")
        self._remember(event)
        edges = self._routes.get(event.camera_id)
        if not edges:
            return Prediction("no_route")
        if previous is None:
            return Prediction("tracking")
        candidates = self._rank(edges, previous, event, now_ms)
        if not candidates:
            return Prediction("tracking")
        best = candidates[0]
        if best.expires_at_ms <= now_ms:
            return Prediction("expired", candidates=candidates)
        confidence = min(best.score, best.score / sum(candidate.score for candidate in candidates))
        if (
            confidence < self._confidence_threshold
            or len(candidates) > 1
            and best.score - candidates[1].score < self._ambiguity_margin
        ):
            return Prediction("ambiguous", candidates=candidates)
        active = self._hints.get(event.track_key)
        if active is not None:
            return Prediction("duplicate", candidates=candidates)
        hint = HandoverHint(
            hint_id=uuid5(NAMESPACE_URL, f"{event.event_id}:{best.camera_id}"),
            source_track=SourceTrack(
                node_id=event.node_id, camera_id=event.camera_id, local_track_id=event.local_track_id
            ),
            target_camera_id=best.camera_id,
            confidence=round(confidence, 6),
            estimated_arrival_ms=best.estimated_arrival_ms,
            expires_at_ms=best.expires_at_ms,
        )
        if len(self._hints) >= self._track_limit:
            return Prediction("capacity", candidates=candidates)
        self._hints[event.track_key] = hint
        return Prediction("hint", hint, candidates)
