"""Choose how many pictures per second one camera deserves right now."""

from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class PaceConfig:
    """Equal idle and active rates switch pacing off."""

    idle_fps: float = 2
    active_fps: float = 5
    hold_ms: int = 3_000

    def __post_init__(self) -> None:
        if not all(isfinite(rate) for rate in (self.idle_fps, self.active_fps)):
            raise ValueError("frame rates must be finite")
        if not 0 < self.idle_fps <= self.active_fps:
            raise ValueError("idle rate must be positive and not above the active rate")
        if self.hold_ms < 0:
            raise ValueError("hold time must be nonnegative")


@dataclass(frozen=True)
class Pace:
    state: str
    fps: float


class Pacer:
    """One camera. All times are in milliseconds on the same clock."""

    def __init__(self, config: PaceConfig) -> None:
        self.config = config
        self._active_until = -1
        self._wake_until = -1

    def saw_something(self, now_ms: int) -> None:
        self._active_until = max(self._active_until, now_ms + self.config.hold_ms)

    def wake(self, until_ms: int) -> bool:
        """The Head expects an arrival. Return True when this extends the wake time."""
        if until_ms <= self._wake_until:
            return False
        self._wake_until = until_ms
        return True

    def decide(self, now_ms: int, *, head_reachable: bool) -> Pace:
        """Without the Head nobody can warn this camera, so it stays fully alert."""
        config = self.config
        if config.idle_fps == config.active_fps:
            return Pace("steady", config.active_fps)
        if now_ms <= self._active_until:
            return Pace("active", config.active_fps)
        if now_ms <= self._wake_until:
            return Pace("waking", config.active_fps)
        if not head_reachable:
            return Pace("on_guard", config.active_fps)
        return Pace("idle", config.idle_fps)
