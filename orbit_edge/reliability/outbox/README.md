# CORE-08 — Durable offline outbox

This standalone core persists validated `DetectionEvent` and `TrackEvent` payloads in SQLite, bounds storage (default 10,000 entries / 50 MiB per NFR-06), retries failed deliveries with capped exponential backoff and jitter, and deletes an entry only after a valid accepted `EventAck`.

```sh
python -m pytest -q tests/reliability
python -m orbit_edge.reliability.outbox
```

## Contracts and behavior

- **Validation**: Accepts starter `orbit_edge.contracts.DetectionEvent`, v1 `DetectionEvent` (with `detections[]`), and `orbit_edge.handover.models.TrackEvent`. Tolerates unknown extra fields and rejects malformed payloads or unsupported `schema_version` without corrupting stored state.
- **Durability**: SQLite WAL mode with `PRAGMA synchronous=FULL`, transactional `BEGIN IMMEDIATE` writes, unique `event_id` primary key, and persisted counters (`outbox_meta`) across reopen/restart.
- **Retry & Dead-letter**: Failed sends, timeouts (both raised `TimeoutError` and stale `sent` rows reclaimed after `send_timeout_ms`), NACKs, and invalid/mismatched acks never delete the event. Entries transition to `dead_letter` once `attempts >= max_attempts`.
- **Acknowledgements**: Valid `EventAck` matching the expected `event_id` with `accepted=True` (including `duplicate=True`) deletes the stored row. Duplicate acks for already-deleted IDs return `duplicate_ack` idempotently.

## Standalone fixture

`python -m orbit_edge.reliability.outbox` runs a reproducible scenario using a temporary SQLite database and an in-memory deduplicating `ReceiverFixture` covering disconnected enqueue, duplicate/version rejection, DB reopen, partial replay, invalid ack, timeout, and dead-letter exhaustion.
