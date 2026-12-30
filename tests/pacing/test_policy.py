import pytest

from orbit_edge.pacing import PaceConfig, Pacer


def state(pacer, now, head=True):
    return pacer.decide(now, head_reachable=head).state


def test_quiet_camera_slows_down_and_a_person_speeds_it_up():
    pacer = Pacer(PaceConfig(idle_fps=1, active_fps=5, hold_ms=3_000))
    assert pacer.decide(0, head_reachable=True).fps == 1
    pacer.saw_something(1_000)
    assert pacer.decide(1_000, head_reachable=True).fps == 5
    assert state(pacer, 4_000) == "active"
    assert state(pacer, 4_001) == "idle"


def test_prediction_wakes_the_camera_until_the_deadline():
    pacer = Pacer(PaceConfig())
    assert pacer.wake(5_000)
    assert state(pacer, 5_000) == "waking"
    assert state(pacer, 5_001) == "idle"
    assert not pacer.wake(4_000)


def test_losing_the_head_keeps_the_camera_alert():
    pacer = Pacer(PaceConfig(idle_fps=1, active_fps=5))
    pace = pacer.decide(0, head_reachable=False)
    assert (pace.state, pace.fps) == ("on_guard", 5)


def test_equal_rates_disable_pacing():
    pacer = Pacer(PaceConfig(idle_fps=5, active_fps=5))
    assert state(pacer, 0) == state(pacer, 0, head=False) == "steady"


@pytest.mark.parametrize("values", [(0, 5), (6, 5), (float("nan"), 5), (1, float("inf"))])
def test_invalid_rates(values):
    with pytest.raises(ValueError):
        PaceConfig(idle_fps=values[0], active_fps=values[1])
