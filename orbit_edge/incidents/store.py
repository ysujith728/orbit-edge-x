"""SQLite log of alerts and what the operator found when they checked."""

import json
import sqlite3
from enum import StrEnum
from pathlib import Path
from threading import Lock
from typing import Annotated
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field

SCHEMA = """
CREATE TABLE IF NOT EXISTS alerts (
    id TEXT PRIMARY KEY, status TEXT NOT NULL, at_ms INTEGER NOT NULL,
    body TEXT NOT NULL, verdict TEXT, note TEXT, reviewed_at_ms INTEGER
);
CREATE INDEX IF NOT EXISTS alerts_time ON alerts(at_ms);
CREATE TABLE IF NOT EXISTS missed (
    id TEXT PRIMARY KEY, at_ms INTEGER NOT NULL, note TEXT NOT NULL
);
"""


class Verdict(StrEnum):
    REAL = "real"
    FALSE_ALARM = "false_alarm"
    UNCLEAR = "unclear"


class Review(BaseModel):
    model_config = ConfigDict(frozen=True, extra="ignore")

    verdict: Verdict
    note: Annotated[str, Field(max_length=200)] = ""


class Score(BaseModel):
    """Ratios are None until there is something to divide by."""

    model_config = ConfigDict(frozen=True)

    real: int
    false_alarm: int
    unclear: int
    unreviewed: int
    missed: int
    precision: float | None
    recall: float | None


class IncidentStore:
    """Reopening the same file brings back earlier alerts and verdicts."""

    def __init__(self, path: str | Path = ":memory:", *, max_rows: int = 5_000) -> None:
        if max_rows < 1:
            raise ValueError("max_rows must be positive")
        if str(path) != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self._max_rows = max_rows
        self._lock = Lock()
        self._db = sqlite3.connect(str(path), check_same_thread=False)
        self._db.execute("PRAGMA journal_mode=WAL")
        self._db.executescript(SCHEMA)

    def save(self, alert: dict) -> None:
        """Insert or update an alert without touching an existing verdict."""
        body = {key: value for key, value in alert.items() if key != "review"}
        with self._lock, self._db:
            self._db.execute(
                "INSERT INTO alerts (id, status, at_ms, body) VALUES (?,?,?,?) "
                "ON CONFLICT(id) DO UPDATE SET status=excluded.status, "
                "at_ms=excluded.at_ms, body=excluded.body",
                (alert["id"], alert["status"], alert["timestamp_ms"], json.dumps(body)),
            )
            self._db.execute(
                "DELETE FROM alerts WHERE id IN (SELECT id FROM alerts "
                "ORDER BY at_ms DESC, id LIMIT -1 OFFSET ?)",
                (self._max_rows,),
            )

    def review(self, alert_id: str, review: Review, now_ms: int) -> dict:
        with self._lock, self._db:
            changed = self._db.execute(
                "UPDATE alerts SET verdict=?, note=?, reviewed_at_ms=? WHERE id=?",
                (review.verdict.value, review.note.strip(), now_ms, alert_id),
            ).rowcount
            if not changed:
                raise KeyError(alert_id)
            row = self._db.execute(
                "SELECT body, verdict, note, reviewed_at_ms FROM alerts WHERE id=?",
                (alert_id,),
            ).fetchone()
        return self._view(row)

    def log_missed(self, note: str, now_ms: int) -> str:
        """The operator saw someone fail to arrive and no alert was raised."""
        note = note.strip()
        if len(note) > 200:
            raise ValueError("note must be at most 200 characters")
        missed_id = str(uuid4())
        with self._lock, self._db:
            self._db.execute("INSERT INTO missed VALUES (?,?,?)", (missed_id, now_ms, note))
        return missed_id

    def recent(self, limit: int = 100) -> list[dict]:
        with self._lock:
            rows = self._db.execute(
                "SELECT body, verdict, note, reviewed_at_ms FROM alerts "
                "ORDER BY at_ms DESC, id LIMIT ?",
                (limit,),
            ).fetchall()
        return [self._view(row) for row in rows]

    @staticmethod
    def _view(row: tuple) -> dict:
        review = (
            {"verdict": row[1], "note": row[2], "at_ms": row[3]} if row[1] else None
        )
        return json.loads(row[0]) | {"review": review}

    def score(self) -> Score:
        """Only alerts that claimed someone was missing can be right or wrong."""
        with self._lock:
            counts = dict(
                self._db.execute(
                    "SELECT COALESCE(verdict, 'unreviewed'), COUNT(*) FROM alerts "
                    "WHERE status IN ('missing', 'arrived_late') GROUP BY 1"
                ).fetchall()
            )
            missed = self._db.execute("SELECT COUNT(*) FROM missed").fetchone()[0]
        real, false_alarm = counts.get("real", 0), counts.get("false_alarm", 0)
        return Score(
            real=real,
            false_alarm=false_alarm,
            unclear=counts.get("unclear", 0),
            unreviewed=counts.get("unreviewed", 0),
            missed=missed,
            precision=real / (real + false_alarm) if real + false_alarm else None,
            recall=real / (real + missed) if real + missed else None,
        )

    def close(self) -> None:
        with self._lock:
            self._db.close()
