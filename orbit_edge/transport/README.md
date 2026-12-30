# CORE-04 — Communication and peer execution

This package implements the standalone v1 HTTP transport adapter, peer task
execution server/client, and an optional metadata-only NanoMQ QoS 1 adapter.
No new mandatory dependency is added to `requirements.txt`.

```sh
python -m pytest -q tests/transport
python -m orbit_edge.transport demo
```

To run the standalone peer server in a separate process for loopback testing,
set `ORBIT_TRANSPORT_TOKEN` locally (never commit tokens):

```sh
ORBIT_TRANSPORT_TOKEN=<your-local-token> python -m orbit_edge.transport serve --host 127.0.0.1 --port 8766
```

## Endpoints and contracts

- `GET /health` — unauthenticated status and bounded buffer counts.
- `POST /v1/events` — Bearer-authenticated idempotent event receiver returning `EventAck`.
  Accepts both `orbit_edge.contracts.DetectionEvent` and generic v1 dict envelopes
  (including `shared.detection.DetectionEvent` dumps) with `schema_version == 1`
  (or `version == 1`) and a valid UUID `event_id`. Unknown additive fields are preserved.
- `POST /v1/tasks` — Bearer-authenticated bounded peer task executor returning `TaskResult`.
  Enforces capability checks, decoded payload byte limits, monotonic `assignment_epoch`
  fencing, task deadlines, and idempotency keyed by `(task_id, attempt, assignment_epoch)`.

## Optional NanoMQ adapter (SOR-16)

`NanoMqMetadataAdapter` publishes validated metadata JSON to:

- `orbit/v1/nodes/{node_id}/telemetry`
- `orbit/v1/nodes/{node_id}/tracks`
- `orbit/nodes/{node_id}/telemetry` (legacy migration helper only)

It uses QoS 1 by default and requires an injected `MqttPublisher` (or real
broker wrapper). When no publisher is configured it raises
`TransportUnavailableError`. Task commands remain exclusively on the HTTP
control channel.

**Status note:** Live NanoMQ broker evaluation and multi-laptop LAN measurements
remain pending for INT-01 / INT-04. The demo and unit tests use loopback HTTP
and an in-memory `FakeMqttPublisher` stub (`simulated_broker: true`).
