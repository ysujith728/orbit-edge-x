# Shared interfaces

## Contract-first integration

The main branch's `orbit_edge/contracts.py` is the first runnable envelope fixture. Component contracts below are v1 design targets. Agree on names, validation and compatibility before adding production code. Fixture implementations must supply predictable inputs and failure cases.

The merged `shared/_resource_event.py`, `shared/telemetry.py` and `shared/task.py` provide existing typed Pydantic v1 resource/task envelopes. Preserve their public fields. In adapters, convert `timestamp` (timezone-aware UTC datetime) to epoch milliseconds, `available_memory_mb` (decimal MB) to bytes, retain `event_id`, map `cpu_percent` to `cpu_pct`, and retain positive `attempt_id` as the task-attempt identifier. For tasks, `clip_id` is the portable payload reference and `task_type` is capability/type. New optional fields for queue, RTT, profiling or epoch must be reviewed by component owners. The original telemetry topic `orbit/nodes/{node_id}/telemetry` is supported during migration to the namespaced v1 topic if the MQTT adapter is adopted.

| Type | Required fields and units | Producer → consumer |
|---|---|---|
| NodeRegistration | node_id UUID/opaque persistent ID, endpoint, capabilities {cpu_cores, memory_bytes, providers, models}, cameras[], version | C01 worker → Head |
| Telemetry | node_id, sample_seq, timestamp_ms, cpu_pct, available_memory_bytes, queue_depth, inference_ms, rtt_ms; optional GPU/battery null | C03 → C01/C07 |
| Frame | camera_id, sequence, captured_at_ms, width, height, pixel format, local frame reference | C02 → C06 |
| DetectionEvent | event_id UUID, node_id, camera_id, frame_seq, captured_at_ms, detections [{label,bbox_xyxy,confidence}], synthetic, schema_version | C02 → C06/C08 |
| TrackEvent | event_id, node_id, camera_id, timestamp_ms, local_track_id, label, bbox, optional appearance descriptor, synthetic, schema_version | C06 → C10/C05 |
| HandoverHint | hint_id, source_track, target_camera_id, confidence, estimated_arrival_ms, expires_at_ms | C05 → C07/C10 |
| PlacementDecision | decision_id, task_id, chosen_node, alternatives, score_components, reason, leader_epoch, assignment_epoch, expires_at_ms | C07 → worker/C09 |
| PeerTask | task_id UUID, attempt, source_node, capability, payload_ref or bounded bytes, deadline_ms, assignment_epoch | C04 ↔ C02 |
| TaskResult | task_id, attempt, assignment_epoch, status, result, execution_ms | C04 → caller |
| ProfilePolicy | policy_id, camera_id, profile_id, min_quality, expires_at_ms, leader_epoch | C11 → C02 |
| EventAck | event_id, accepted, duplicate, optional error | Head → C08 |

## Live slice messages (INT-01)

These are version 1 additions. Older dashboards and Heads ignore fields they do not know.

| Type | Fields | Producer → consumer |
|---|---|---|
| StreamReport | camera_id, kind (network, device, file, synthetic), status, fps or null, frames_received, frames_skipped, reconnects | C13 worker → Head |
| Arrival | arrival_id (same as hint_id), label, source and target camera, status, left_at_ms, expected_at_ms, deadline_ms | C14 → C09 |
| SearchQuery / Sighting | labels, colour, since_ms, until_ms, limit / node, camera, track, label, colour, first and last seen | C15 Head ↔ worker |
| WhatIfReport | failed_node, verdict, cameras with moves_to and reason, `simulated: true` | C16 → C09 |
| Snapshot additions | `head` (fixed or elected), `links` (stream, control, predicted), `alerts` with `hidden_area` and `review`, `site`, `camera_health` | Head → C09 |
| Wake list | camera_id, until_ms in Head time | C17 Head → worker |
| Review | verdict (real, false_alarm, unclear), note up to 200 characters | C09 → C18 |
| Report | totals, delay, early wake time, arrivals, score, laptops, cameras, `synthetic` | C18 → C09 and files |

| Route | Who may call it |
|---|---|
| `POST /v1/nodes/register`, `/v1/telemetry`, `/v1/tracks`, `/v1/streams`, `/v1/wake` | Workers with a token. From the LAN only when the Head runs with `--lan` |
| `GET /v1/snapshot`, `/v1/events/live`, `/v1/ask`, `/v1/what-if` | The dashboard on the Head's own computer |
| `GET /v1/history`, `/v1/report`, `POST /v1/alerts/{id}/review`, `POST /v1/alerts/missed` | The dashboard on the Head's own computer. Only JSON from its own page is accepted |
| `GET /v1/health` | Any laptop, for the pre-run check |
| `GET /v1/clips/link` | The dashboard on the Head's own computer. Returns a signed link, never a picture |
| `POST /v1/search` on each worker | The Head, with the join token |
| `GET /v1/clips/index`, `/v1/clips/picture`, `/v1/clips/ghost` on each worker | Anyone holding a signed link for that camera and time |

**Video on request.** A worker keeps analysed pictures that show a detection, in memory, for 10 minutes by default (`--clip-minutes`, 0 turns video off). A clip link covers one camera for at most one minute and expires after 5 minutes. A live link expires after 1 minute and is renewed while someone watches. A ghost link returns 17 body points per person as JSON and cannot open the picture. `after` names the last update a viewer has, and 204 means nothing newer. Links are signed with a key derived from the join token. `StreamUpdate.video_bytes` is an optional count of picture bytes sent to viewers, and the report adds it to `totals.video_bytes`. Connections are not encrypted until CORE-19, so use a private network.

Registration and telemetry replies include `head_time_ms`. Workers use it to report in Head time, so laptop clocks need not match.

**HandoverHint meaning.** The scheduler keeps room on the target camera's laptop. It does not send extra work there.

## Endpoints and transport

Review prototype uses HTTP `GET /health`, `GET /snapshot`, `POST /events`. Target REST paths: `POST /v1/nodes/register`, `POST /v1/nodes/{id}/heartbeat`, `POST /v1/events`, `POST /v1/tasks`, `GET /v1/snapshot`, and WebSocket `/v1/events/live`. Head default 8765 (starter), worker peer port 8766, dashboard dev port 5173, optional MQTT 1883 in private testbed (8883 TLS), consensus 2379/2380 reserved for an etcd trial. Configure actual ports and bind addresses per node.

Optional NanoMQ topics `orbit/v1/nodes/{node_id}/telemetry`, `orbit/v1/nodes/{node_id}/tracks`; explicit scoped subscriptions, QoS 1 for acknowledged delivery testing, deduplicate by event_id. Include event version and source. HTTP adapter remains available. Commands and assignment state stay on authoritative control channel.

## States and semantics

- Membership: pending → active → suspected → offline, or active → draining → removed. Rejoin authenticates and reconciles; status freshness tracks last sequence.
- Tasks: pending → reserved → running → succeeded/failed/expired; retries retain task_id, increment attempt. Epoch validation rejects stale commands/results. One active assignment per task under atomic reservation.
- Outbox: pending → sent → acknowledged; timeout returns to pending. Insert event before transmit, delete only after valid ack. Receiver dedup is persistent within documented retention. At-least-once delivery.
- Snapshot consumers replace full state on connect, then apply ordered deltas; missing sequence forces resnapshot. Unknown fields tolerated, unsupported major version rejected.
- IDs and camera ownership have a defined scope. A global track ID is ephemeral within one experiment/session. Null telemetry means unavailable. Do not convert null to 0.
- Credentials stored outside Git. Validate sizes, types, ranges, timestamps, roles and task payload permission. Reject malformed or incompatible input.

## Fixture policy

A fixture may be hand-authored JSON or deterministic generated data. Use `synthetic: true` and stable IDs for unit checks; replace with real adapters only during integration. Each core PR includes a sample input/output and a schema compatibility check.
