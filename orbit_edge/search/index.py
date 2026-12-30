"""Bounded per-laptop record of what each local track looked like and when."""

import sqlite3
from pathlib import Path
from threading import Lock
from uuid import uuid4

from orbit_edge.handover.models import TrackEvent

from .models import SearchQuery, Sighting

SCHEMA = """
CREATE TABLE IF NOT EXISTS sightings (
    session TEXT, node_id TEXT, camera_id TEXT, track_id TEXT,
    label TEXT NOT NULL, colour TEXT, synthetic INTEGER NOT NULL,
    first_seen_ms INTEGER NOT NULL, last_seen_ms INTEGER NOT NULL,
    PRIMARY KEY (session, node_id, camera_id, track_id)
);
CREATE INDEX IF NOT EXISTS sightings_time ON sightings(last_seen_ms);
"""


class SightingIndex:
    """One row per track. The session keeps restarted track numbers apart."""

    def __init__(
        self,
        path: str | Path = ":memory:",
        *,
        max_rows: int = 10_000,
        max_age_ms: int = 24 * 3_600_000,
    ) -> None:
        if max_rows < 1 or max_age_ms < 1:
            raise ValueError("retention limits must be positive")
        self._max_rows = max_rows
        self._max_age_ms = max_age_ms
        self._session = uuid4().hex
        self._lock = Lock()
        self._db = sqlite3.connect(str(path), check_same_thread=False)
        self._db.execute("PRAGMA journal_mode=WAL")
        self._db.executescript(SCHEMA)

    def record(self, event: TrackEvent, colour: str | None = None) -> None:
        with self._lock, self._db:
            added = self._db.execute(
                "INSERT INTO sightings VALUES (?,?,?,?,?,?,?,?,?) "
                "ON CONFLICT DO NOTHING",
                (
                    self._session, event.node_id, event.camera_id, event.local_track_id,
                    event.label, colour, event.synthetic, event.timestamp_ms,
                    event.timestamp_ms,
                ),
            ).rowcount
            if added:
                self._prune(event.timestamp_ms)
                return
            self._db.execute(
                "UPDATE sightings SET last_seen_ms = MAX(last_seen_ms, ?), "
                "colour = COALESCE(colour, ?) "
                "WHERE session=? AND node_id=? AND camera_id=? AND track_id=?",
                (event.timestamp_ms, colour, self._session, *event.track_key),
            )

    def _prune(self, now_ms: int) -> None:
        self._db.execute(
            "DELETE FROM sightings WHERE last_seen_ms < ?", (now_ms - self._max_age_ms,)
        )
        self._db.execute(
            "DELETE FROM sightings WHERE rowid IN (SELECT rowid FROM sightings "
            "ORDER BY last_seen_ms DESC LIMIT -1 OFFSET ?)",
            (self._max_rows,),
        )

    def search(self, query: SearchQuery) -> list[Sighting]:
        clauses = ["last_seen_ms >= ?", "first_seen_ms <= ?"]
        values: list[object] = [query.since_ms, query.until_ms]
        if query.labels:
            clauses.append(f"label IN ({','.join('?' * len(query.labels))})")
            values.extend(query.labels)
        if query.colour:
            clauses.append("colour = ?")
            values.append(query.colour)
        with self._lock:
            rows = self._db.execute(
                "SELECT node_id, camera_id, track_id, label, colour, first_seen_ms, "
                f"last_seen_ms, synthetic FROM sightings WHERE {' AND '.join(clauses)} "
                "ORDER BY last_seen_ms DESC LIMIT ?",
                (*values, query.limit),
            ).fetchall()
        return [
            Sighting(
                node_id=row[0], camera_id=row[1], local_track_id=row[2], label=row[3],
                colour=row[4], first_seen_ms=row[5], last_seen_ms=row[6],
                synthetic=bool(row[7]),
            )
            for row in rows
        ]

    def close(self) -> None:
        with self._lock:
            self._db.close()
