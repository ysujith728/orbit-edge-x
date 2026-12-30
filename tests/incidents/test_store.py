import pytest
from pydantic import ValidationError

from orbit_edge.incidents import IncidentStore, Review


def alert(number, status="missing", at=1_000):
    return {"id": f"alert-{number}", "status": status, "timestamp_ms": at + number, "title": "t"}


def test_alerts_and_verdicts_survive_a_restart(tmp_path):
    path = tmp_path / "head" / "incidents.sqlite"
    store = IncidentStore(path)
    store.save(alert(1))
    store.review("alert-1", Review(verdict="real", note=" sat on the stairs "), 5_000)
    store.close()
    again = IncidentStore(path)
    (row,) = again.recent()
    assert row["review"] == {"verdict": "real", "note": "sat on the stairs", "at_ms": 5_000}
    again.close()


def test_late_arrival_updates_the_alert_and_keeps_the_verdict():
    store = IncidentStore()
    store.save(alert(1))
    store.review("alert-1", Review(verdict="false_alarm"), 5_000)
    store.save(alert(1, "arrived_late", 9_000))
    (row,) = store.recent()
    assert (row["status"], row["review"]["verdict"]) == ("arrived_late", "false_alarm")


def test_score_counts_only_claims_and_never_invents_a_ratio():
    store = IncidentStore()
    assert store.score().precision is None and store.score().recall is None
    for number in range(5):
        store.save(alert(number))
    store.save(alert(9, "unverifiable"))
    for number, verdict in enumerate(("real", "real", "false_alarm", "unclear")):
        store.review(f"alert-{number}", Review(verdict=verdict), 1)
    store.log_missed("no alert for the second walker", 2)
    score = store.score()
    assert (score.real, score.false_alarm, score.unclear, score.unreviewed) == (2, 1, 1, 1)
    assert score.precision == score.recall == pytest.approx(2 / 3)


def test_store_is_bounded_and_rejects_bad_input():
    store = IncidentStore(max_rows=2)
    for number in range(4):
        store.save(alert(number))
    assert [row["id"] for row in store.recent()] == ["alert-3", "alert-2"]
    with pytest.raises(KeyError):
        store.review("nobody", Review(verdict="real"), 1)
    with pytest.raises(ValidationError):
        Review(verdict="maybe")
    with pytest.raises(ValueError):
        store.log_missed("x" * 201, 1)
