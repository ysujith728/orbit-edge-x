"""Turn handover hints into expected arrivals and report the ones that never happen."""

from collections import OrderedDict
from collections.abc import Callable
from dataclasses import dataclass

from orbit_edge.handover.models import HandoverHint, TrackEvent

from .models import Arrival, ArrivalStatus

TrackKey = tuple[str, str, str]


@dataclass
class _Expectation:
    arrival: Arrival
    source: TrackKey
    travel_ms: int
    window_ms: int
    blind: bool = False


class ArrivalMonitor:
    """Matches by camera, label and time only; it never claims to know identity.

    ``observe`` consumes every track event, ``expect`` registers a hint and
    ``tick`` closes expired windows. The caller serializes access.
    """

    def __init__(
        self,
        *,
        grace_ms: int = 2_000,
        clock_skew_ms: int = 1_000,
        late_window_ms: int = 60_000,
        limit: int = 256,
        track_limit: int = 4_096,
    ) -> None:
        if min(grace_ms, clock_skew_ms, late_window_ms) < 0:
            raise ValueError("time allowances must be nonnegative")
        if min(limit, track_limit) < 1:
            raise ValueError("state limits must be positive")
        self._grace_ms = grace_ms
        self._skew_ms = clock_skew_ms
        self._late_ms = late_window_ms
        self._limit = limit
        self._track_limit = track_limit
        self._open: OrderedDict[str, _Expectation] = OrderedDict()
        self._seen: OrderedDict[TrackKey, None] = OrderedDict()
        self.rejected = 0

    def pending(self) -> tuple[Arrival, ...]:
        return tuple(
            item.arrival
            for item in self._open.values()
            if item.arrival.status is ArrivalStatus.PENDING
        )

    def expect(self, hint: HandoverHint, event: TrackEvent) -> Arrival | None:
        """Start waiting for the object in ``event`` at the hinted camera."""
        key = str(hint.hint_id)
        if key in self._open or any(
            item.source == event.track_key
            and item.arrival.target_camera_id == hint.target_camera_id
            and item.arrival.status is ArrivalStatus.PENDING
            for item in self._open.values()
        ):
            return None  # Somebody lingering at the exit is still one person.
        if len(self._open) >= self._limit:
            self.rejected += 1
            return None
        window = hint.expires_at_ms - event.timestamp_ms + self._grace_ms
        if window <= 0:
            return None
        arrival = Arrival(
            arrival_id=hint.hint_id,
            label=event.label,
            source_camera_id=event.camera_id,
            target_camera_id=hint.target_camera_id,
            status=ArrivalStatus.PENDING,
            left_at_ms=event.timestamp_ms,
            expected_at_ms=hint.estimated_arrival_ms,
            deadline_ms=event.timestamp_ms + window,
            synthetic=event.synthetic,
        )
        self._open[key] = _Expectation(
            arrival,
            event.track_key,
            max(0, hint.estimated_arrival_ms - event.timestamp_ms),
            window,
        )
        return arrival

    def observe(self, event: TrackEvent) -> tuple[Arrival, ...]:
        """Apply one track event and return the arrivals it changed."""
        is_new = event.track_key not in self._seen
        self._seen[event.track_key] = None
        self._seen.move_to_end(event.track_key)
        if len(self._seen) > self._track_limit:
            self._seen.popitem(last=False)

        for item in self._open.values():
            arrival = item.arrival
            if (
                item.source == event.track_key
                and arrival.status is ArrivalStatus.PENDING
                and event.timestamp_ms > arrival.left_at_ms
            ):
                # Still visible at the first camera, so the clock has not started.
                item.arrival = arrival.model_copy(
                    update={
                        "left_at_ms": event.timestamp_ms,
                        "expected_at_ms": event.timestamp_ms + item.travel_ms,
                        "deadline_ms": event.timestamp_ms + item.window_ms,
                    }
                )
        if not is_new:
            return ()
        return self._match(event) or self._note_return(event)

    def _match(self, event: TrackEvent) -> tuple[Arrival, ...]:
        candidates = [
            (key, item)
            for key, item in self._open.items()
            if item.arrival.target_camera_id == event.camera_id
            and item.arrival.label == event.label
            and event.timestamp_ms >= item.arrival.left_at_ms - self._skew_ms
        ]
        if not candidates:
            return ()
        # A live expectation wins over an already missed one, then oldest first.
        key, item = min(
            candidates,
            key=lambda pair: (
                pair[1].arrival.status is not ArrivalStatus.PENDING,
                pair[1].arrival.deadline_ms,
            ),
        )
        # An alert that was already raised is resolved as late, even if the record says on time.
        on_time = (
            event.timestamp_ms <= item.arrival.deadline_ms
            and item.arrival.status is ArrivalStatus.PENDING
        )
        status = ArrivalStatus.ARRIVED if on_time else ArrivalStatus.ARRIVED_LATE
        del self._open[key]
        return (self._close(item.arrival, status, event.timestamp_ms),)

    def _note_return(self, event: TrackEvent) -> tuple[Arrival, ...]:
        """Someone similar reappeared at the first camera. Never cancel on a guess."""
        for item in self._open.values():
            arrival = item.arrival
            if (
                arrival.status is ArrivalStatus.PENDING
                and not arrival.may_have_returned
                and arrival.source_camera_id == event.camera_id
                and arrival.label == event.label
                and event.timestamp_ms > arrival.left_at_ms
            ):
                item.arrival = arrival.model_copy(update={"may_have_returned": True})
                return (item.arrival,)
        return ()

    def tick(
        self, now_ms: int, camera_live: Callable[[str], bool]
    ) -> tuple[Arrival, ...]:
        """Expire windows. A camera that was down cannot prove anyone is missing."""
        changed = []
        for key, item in list(self._open.items()):
            arrival = item.arrival
            if arrival.status is ArrivalStatus.MISSING:
                if now_ms - arrival.deadline_ms > self._late_ms:
                    del self._open[key]
                continue
            item.blind = item.blind or not camera_live(arrival.target_camera_id)
            if now_ms <= arrival.deadline_ms:
                continue
            if item.blind:
                del self._open[key]
                changed.append(self._close(arrival, ArrivalStatus.UNVERIFIABLE, now_ms))
            else:
                item.arrival = self._close(arrival, ArrivalStatus.MISSING, now_ms)
                changed.append(item.arrival)
        return tuple(changed)

    @staticmethod
    def _close(arrival: Arrival, status: ArrivalStatus, at_ms: int) -> Arrival:
        return arrival.model_copy(update={"status": status, "resolved_at_ms": at_ms})
