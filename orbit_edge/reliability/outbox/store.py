"""SQLite-backed transactional durable outbox with bounded storage and retry."""

import json
from pathlib import Path
import random
import sqlite3
from typing import Any

from orbit_edge.contracts import DetectionEvent, now_ms
from orbit_edge.handover.models import TrackEvent

from .models import (
    AckResult,
    ClockMs,
    EnqueueResult,
    EventAck,
    FlushSummary,
    OutboxConfig,
    OutboxEntry,
    OutboxEventKind,
    OutboxStats,
    OutboxStatus,
    RngFn,
    Sender,
    parse_event_ack,
    validate_event_payload,
    RefusedForever,
)

_META_KEYS = (
    "dropped_count",
    "acked_count",
    "duplicate_suppressed_count",
    "invalid_ack_count",
    "retry_count",
    "timeout_count",
    "refused_count",
)

_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS outbox (
    event_id TEXT PRIMARY KEY,
    event_kind TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    payload_bytes INTEGER NOT NULL,
    schema_version INTEGER NOT NULL,
    status TEXT NOT NULL CHECK(status IN ('pending', 'sent', 'dead_letter')),
    attempts INTEGER NOT NULL DEFAULT 0,
    next_attempt_at_ms INTEGER NOT NULL,
    created_at_ms INTEGER NOT NULL,
    updated_at_ms INTEGER NOT NULL,
    sent_at_ms INTEGER,
    last_error TEXT
);

CREATE INDEX IF NOT EXISTS idx_outbox_status_due
ON outbox(status, next_attempt_at_ms, created_at_ms);

CREATE TABLE IF NOT EXISTS outbox_meta (
    key TEXT PRIMARY KEY,
    value INTEGER NOT NULL
);
"""


class DurableOutbox:
    """Durable, bounded, transactional SQLite outbox for at-least-once delivery."""

    def __init__(
        self,
        db_path: str | Path,
        config: OutboxConfig | None = None,
        *,
        clock_ms: ClockMs = now_ms,
        rng: RngFn = random.random,
    ) -> None:
        self.db_path = Path(db_path)
        if str(db_path) != ":memory:":
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.config = config or OutboxConfig()
        self._clock_ms = clock_ms
        self._rng = rng
        self._conn = sqlite3.connect(
            str(db_path),
            isolation_level=None,
            timeout=5.0,
        )
        self._conn.row_factory = sqlite3.Row
        self._init_db()

    def _init_db(self) -> None:
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute("PRAGMA synchronous=FULL")
        self._conn.execute("PRAGMA busy_timeout=5000")
        self._conn.executescript(_SCHEMA_SQL)
        self._conn.execute("BEGIN IMMEDIATE")
        try:
            for key in _META_KEYS:
                self._conn.execute(
                    "INSERT OR IGNORE INTO outbox_meta(key, value) VALUES (?, 0)",
                    (key,),
                )
            self._conn.execute("COMMIT")
        except Exception:
            self._conn.execute("ROLLBACK")
            raise

    def close(self) -> None:
        self._conn.close()

    def __enter__(self) -> "DurableOutbox":
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self.close()

    def _inc_meta(self, key: str, delta: int = 1) -> None:
        self._conn.execute(
            "UPDATE outbox_meta SET value = value + ? WHERE key = ?",
            (delta, key),
        )

    def _row_to_entry(self, row: sqlite3.Row) -> OutboxEntry:
        return OutboxEntry(
            event_id=row["event_id"],
            event_kind=OutboxEventKind(row["event_kind"]),
            payload=json.loads(row["payload_json"]),
            payload_bytes=row["payload_bytes"],
            schema_version=row["schema_version"],
            status=OutboxStatus(row["status"]),
            attempts=row["attempts"],
            next_attempt_at_ms=row["next_attempt_at_ms"],
            created_at_ms=row["created_at_ms"],
            updated_at_ms=row["updated_at_ms"],
            sent_at_ms=row["sent_at_ms"],
            last_error=row["last_error"],
        )

    def backoff_delay_ms(self, attempt: int) -> int:
        """Compute capped exponential backoff with symmetric jitter."""
        exponent = max(0, attempt - 1)
        raw_delay = min(
            self.config.max_delay_ms,
            self.config.base_delay_ms * (2**exponent),
        )
        rng_val = max(0.0, min(1.0, float(self._rng())))
        jitter_factor = 1.0 + (2.0 * rng_val - 1.0) * self.config.jitter_ratio
        delayed = int(round(raw_delay * jitter_factor))
        return max(0, min(self.config.max_delay_ms, delayed))

    def enqueue(
        self,
        event: dict[str, Any] | DetectionEvent | TrackEvent,
    ) -> EnqueueResult:
        """Validate and transactionally persist an event by event_id."""
        try:
            event_id, event_kind, schema_version, _norm, payload_json, payload_bytes = (
                validate_event_payload(event)
            )
        except ValueError as exc:
            return EnqueueResult(status="rejected", error=str(exc))

        if payload_bytes > self.config.max_event_bytes:
            self._conn.execute("BEGIN IMMEDIATE")
            try:
                self._inc_meta("dropped_count")
                self._conn.execute("COMMIT")
            except Exception:
                self._conn.execute("ROLLBACK")
                raise
            return EnqueueResult(
                status="rejected",
                event_id=event_id,
                error=f"event size {payload_bytes} exceeds max_event_bytes {self.config.max_event_bytes}",
            )

        now = self._clock_ms()
        self._conn.execute("BEGIN IMMEDIATE")
        try:
            existing = self._conn.execute(
                "SELECT 1 FROM outbox WHERE event_id = ?",
                (event_id,),
            ).fetchone()
            if existing is not None:
                self._inc_meta("duplicate_suppressed_count")
                self._conn.execute("COMMIT")
                return EnqueueResult(status="duplicate", event_id=event_id)

            usage = self._usage()
            while self._is_full(usage, payload_bytes) and self._forget_oldest_dead_letter():
                usage = self._usage()
            if self._is_full(usage, payload_bytes):
                self._inc_meta("dropped_count")
                self._conn.execute("COMMIT")
                return EnqueueResult(
                    status="rejected",
                    event_id=event_id,
                    error="outbox capacity reached",
                )

            self._conn.execute(
                """
                INSERT INTO outbox (
                    event_id, event_kind, payload_json, payload_bytes,
                    schema_version, status, attempts, next_attempt_at_ms,
                    created_at_ms, updated_at_ms, sent_at_ms, last_error
                ) VALUES (?, ?, ?, ?, ?, ?, 0, ?, ?, ?, NULL, NULL)
                """,
                (
                    event_id,
                    event_kind.value,
                    payload_json,
                    payload_bytes,
                    schema_version,
                    OutboxStatus.PENDING.value,
                    now,
                    now,
                    now,
                ),
            )
            self._conn.execute("COMMIT")
            return EnqueueResult(status="enqueued", event_id=event_id)
        except Exception:
            self._conn.execute("ROLLBACK")
            raise

    def _usage(self) -> sqlite3.Row:
        return self._conn.execute(
            "SELECT COUNT(*) AS cnt, COALESCE(SUM(payload_bytes), 0) AS bytes FROM outbox"
        ).fetchone()

    def _is_full(self, usage: sqlite3.Row, extra_bytes: int) -> bool:
        return (
            usage["cnt"] + 1 > self.config.max_entries
            or usage["bytes"] + extra_bytes > self.config.max_bytes
        )

    def _forget_oldest_dead_letter(self) -> bool:
        """Records that failed for good must not block new ones."""
        removed = self._conn.execute(
            "DELETE FROM outbox WHERE event_id = (SELECT event_id FROM outbox "
            "WHERE status = ? ORDER BY updated_at_ms ASC LIMIT 1)",
            (OutboxStatus.DEAD_LETTER.value,),
        ).rowcount
        return removed > 0

    def _schedule_retry_or_dead_letter(
        self,
        event_id: str,
        attempts: int,
        now: int,
        error: str,
        *,
        is_timeout: bool = False,
        is_invalid_ack: bool = False,
    ) -> OutboxStatus:
        """Caller must hold an active write transaction."""
        if is_timeout:
            self._inc_meta("timeout_count")
        if is_invalid_ack:
            self._inc_meta("invalid_ack_count")

        if attempts >= self.config.max_attempts:
            self._conn.execute(
                """
                UPDATE outbox
                SET status = ?, updated_at_ms = ?, sent_at_ms = NULL, last_error = ?
                WHERE event_id = ?
                """,
                (OutboxStatus.DEAD_LETTER.value, now, error, event_id),
            )
            return OutboxStatus.DEAD_LETTER

        delay_ms = self.backoff_delay_ms(attempts)
        self._inc_meta("retry_count")
        self._conn.execute(
            """
            UPDATE outbox
            SET status = ?, next_attempt_at_ms = ?, updated_at_ms = ?,
                sent_at_ms = NULL, last_error = ?
            WHERE event_id = ?
            """,
            (OutboxStatus.PENDING.value, now + delay_ms, now, error, event_id),
        )
        return OutboxStatus.PENDING

    def reclaim_timed_out(self, now: int | None = None) -> tuple[int, int]:
        """Return timed-out `sent` events to `pending`, or `dead_letter` if cap exhausted.

        Returns (retried_count, dead_lettered_count).
        """
        current_ms = self._clock_ms() if now is None else now
        cutoff_ms = current_ms - self.config.send_timeout_ms
        retried = 0
        dead_lettered = 0

        self._conn.execute("BEGIN IMMEDIATE")
        try:
            rows = self._conn.execute(
                """
                SELECT event_id, attempts
                FROM outbox
                WHERE status = ? AND sent_at_ms IS NOT NULL AND sent_at_ms <= ?
                """,
                (OutboxStatus.SENT.value, cutoff_ms),
            ).fetchall()
            for row in rows:
                new_status = self._schedule_retry_or_dead_letter(
                    row["event_id"],
                    row["attempts"],
                    current_ms,
                    "send acknowledgement timed out",
                    is_timeout=True,
                )
                if new_status == OutboxStatus.DEAD_LETTER:
                    dead_lettered += 1
                else:
                    retried += 1
            self._conn.execute("COMMIT")
        except Exception:
            self._conn.execute("ROLLBACK")
            raise
        return retried, dead_lettered

    def acknowledge(
        self,
        raw_ack: dict[str, Any] | EventAck,
        *,
        expected_event_id: str | None = None,
    ) -> AckResult:
        """Validate an ack and delete the stored event only if the ack is valid and accepted."""
        try:
            ack = parse_event_ack(raw_ack)
        except ValueError as exc:
            self._conn.execute("BEGIN IMMEDIATE")
            try:
                self._inc_meta("invalid_ack_count")
                self._conn.execute("COMMIT")
            except Exception:
                self._conn.execute("ROLLBACK")
                raise
            return AckResult(status="rejected", deleted=False, error=str(exc))

        ack_event_id = str(ack.event_id)
        if expected_event_id is not None and ack_event_id != expected_event_id:
            self._conn.execute("BEGIN IMMEDIATE")
            try:
                self._inc_meta("invalid_ack_count")
                self._conn.execute("COMMIT")
            except Exception:
                self._conn.execute("ROLLBACK")
                raise
            return AckResult(
                status="rejected",
                event_id=ack_event_id,
                deleted=False,
                error=f"ack event_id {ack_event_id} does not match expected {expected_event_id}",
            )

        if not ack.accepted:
            return AckResult(
                status="nack",
                event_id=ack_event_id,
                deleted=False,
                error=ack.error or "event not accepted by receiver",
            )

        self._conn.execute("BEGIN IMMEDIATE")
        try:
            cursor = self._conn.execute(
                "DELETE FROM outbox WHERE event_id = ?",
                (ack_event_id,),
            )
            if cursor.rowcount == 0:
                self._conn.execute("COMMIT")
                return AckResult(
                    status="duplicate_ack",
                    event_id=ack_event_id,
                    deleted=False,
                )
            self._inc_meta("acked_count")
            self._conn.execute("COMMIT")
            return AckResult(
                status="duplicate_ack" if ack.duplicate else "acknowledged",
                event_id=ack_event_id,
                deleted=True,
            )
        except Exception:
            self._conn.execute("ROLLBACK")
            raise

    def flush(self, sender: Sender, *, limit: int = 100) -> FlushSummary:
        """Attempt delivery of due pending events with transactional state updates."""
        if type(limit) is not int or limit < 1:
            raise ValueError("limit must be a positive int")

        now = self._clock_ms()
        reclaimed_retried, reclaimed_dead = self.reclaim_timed_out(now)

        attempted = 0
        acknowledged = 0
        duplicates = 0
        retried = reclaimed_retried
        timed_out = reclaimed_retried + reclaimed_dead
        dead_lettered = reclaimed_dead
        invalid_acks = 0
        refused = 0
        errors: list[str] = []

        rows = self._conn.execute(
            """
            SELECT event_id, payload_json
            FROM outbox
            WHERE status = ? AND next_attempt_at_ms <= ?
            ORDER BY next_attempt_at_ms ASC, created_at_ms ASC
            LIMIT ?
            """,
            (OutboxStatus.PENDING.value, now, limit),
        ).fetchall()

        for row in rows:
            event_id = row["event_id"]
            send_now = self._clock_ms()

            self._conn.execute("BEGIN IMMEDIATE")
            try:
                claimed = self._conn.execute(
                    """
                    UPDATE outbox
                    SET status = ?, attempts = attempts + 1,
                        sent_at_ms = ?, updated_at_ms = ?
                    WHERE event_id = ? AND status = ?
                    """,
                    (
                        OutboxStatus.SENT.value,
                        send_now,
                        send_now,
                        event_id,
                        OutboxStatus.PENDING.value,
                    ),
                )
                if claimed.rowcount == 0:
                    self._conn.execute("COMMIT")
                    continue
                attempts = self._conn.execute(
                    "SELECT attempts FROM outbox WHERE event_id = ?",
                    (event_id,),
                ).fetchone()["attempts"]
                self._conn.execute("COMMIT")
            except Exception:
                self._conn.execute("ROLLBACK")
                raise

            attempted += 1
            payload = json.loads(row["payload_json"])

            try:
                raw_ack = sender(payload)
                finish_now = self._clock_ms()
            except RefusedForever as exc:
                errors.append(f"{event_id}: {exc}")
                refused += 1
                self._conn.execute("BEGIN IMMEDIATE")
                try:
                    self._conn.execute("DELETE FROM outbox WHERE event_id = ?", (event_id,))
                    self._inc_meta("refused_count")
                    self._conn.execute("COMMIT")
                except Exception:
                    self._conn.execute("ROLLBACK")
                    raise
                continue
            except TimeoutError as exc:
                finish_now = self._clock_ms()
                err_msg = str(exc) or "sender timeout"
                errors.append(f"{event_id}: {err_msg}")
                timed_out += 1
                self._conn.execute("BEGIN IMMEDIATE")
                try:
                    new_status = self._schedule_retry_or_dead_letter(
                        event_id,
                        attempts,
                        finish_now,
                        err_msg,
                        is_timeout=True,
                    )
                    self._conn.execute("COMMIT")
                except Exception:
                    self._conn.execute("ROLLBACK")
                    raise
                if new_status == OutboxStatus.DEAD_LETTER:
                    dead_lettered += 1
                else:
                    retried += 1
                continue
            except Exception as exc:
                finish_now = self._clock_ms()
                err_msg = str(exc) or type(exc).__name__
                errors.append(f"{event_id}: {err_msg}")
                self._conn.execute("BEGIN IMMEDIATE")
                try:
                    new_status = self._schedule_retry_or_dead_letter(
                        event_id,
                        attempts,
                        finish_now,
                        err_msg,
                    )
                    self._conn.execute("COMMIT")
                except Exception:
                    self._conn.execute("ROLLBACK")
                    raise
                if new_status == OutboxStatus.DEAD_LETTER:
                    dead_lettered += 1
                else:
                    retried += 1
                continue

            # Async delivery: leave in `sent` until acknowledge() or timeout reclaim.
            if raw_ack is None:
                continue

            ack_result = self.acknowledge(raw_ack, expected_event_id=event_id)
            if ack_result.deleted or ack_result.status == "duplicate_ack":
                if ack_result.deleted:
                    acknowledged += 1
                if ack_result.status == "duplicate_ack":
                    duplicates += 1
                continue

            err_msg = ack_result.error or "invalid or rejected acknowledgement"
            errors.append(f"{event_id}: {err_msg}")
            if ack_result.status == "rejected":
                invalid_acks += 1

            self._conn.execute("BEGIN IMMEDIATE")
            try:
                new_status = self._schedule_retry_or_dead_letter(
                    event_id,
                    attempts,
                    finish_now,
                    err_msg,
                    is_invalid_ack=False,
                )
                self._conn.execute("COMMIT")
            except Exception:
                self._conn.execute("ROLLBACK")
                raise
            if new_status == OutboxStatus.DEAD_LETTER:
                dead_lettered += 1
            else:
                retried += 1

        return FlushSummary(
            attempted=attempted,
            acknowledged=acknowledged,
            duplicates=duplicates,
            retried=retried,
            timed_out=timed_out,
            dead_lettered=dead_lettered,
            invalid_acks=invalid_acks,
            errors=tuple(errors),
            refused=refused,
        )

    def get_entry(self, event_id: str) -> OutboxEntry | None:
        row = self._conn.execute(
            "SELECT * FROM outbox WHERE event_id = ?",
            (event_id,),
        ).fetchone()
        return None if row is None else self._row_to_entry(row)

    def list_entries(
        self,
        status: OutboxStatus | None = None,
        *,
        limit: int = 100,
    ) -> list[OutboxEntry]:
        if status is None:
            rows = self._conn.execute(
                "SELECT * FROM outbox ORDER BY created_at_ms ASC LIMIT ?",
                (limit,),
            ).fetchall()
        else:
            rows = self._conn.execute(
                """
                SELECT * FROM outbox
                WHERE status = ?
                ORDER BY next_attempt_at_ms ASC, created_at_ms ASC
                LIMIT ?
                """,
                (status.value, limit),
            ).fetchall()
        return [self._row_to_entry(row) for row in rows]

    def stats(self) -> OutboxStats:
        counts = {"pending": 0, "sent": 0, "dead_letter": 0}
        total_bytes = 0
        for row in self._conn.execute(
            "SELECT status, COUNT(*) AS cnt, COALESCE(SUM(payload_bytes), 0) AS bytes FROM outbox GROUP BY status"
        ).fetchall():
            counts[row["status"]] = row["cnt"]
            total_bytes += row["bytes"]

        meta = {
            row["key"]: row["value"]
            for row in self._conn.execute("SELECT key, value FROM outbox_meta").fetchall()
        }
        total_entries = counts["pending"] + counts["sent"] + counts["dead_letter"]
        return OutboxStats(
            pending_count=counts["pending"],
            sent_count=counts["sent"],
            dead_letter_count=counts["dead_letter"],
            total_entries=total_entries,
            total_bytes=total_bytes,
            dropped_count=meta.get("dropped_count", 0),
            acked_count=meta.get("acked_count", 0),
            duplicate_suppressed_count=meta.get("duplicate_suppressed_count", 0),
            invalid_ack_count=meta.get("invalid_ack_count", 0),
            retry_count=meta.get("retry_count", 0),
            timeout_count=meta.get("timeout_count", 0),
            refused_count=meta.get("refused_count", 0),
        )
