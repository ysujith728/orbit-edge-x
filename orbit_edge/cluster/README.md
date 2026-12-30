# CORE-01 — Membership registry

This package owns authenticated enrollment, stable worker identity, capability/camera inventory, heartbeat health and graceful removal. It runs independently of the starter detection service, scheduling, and communication peers.

```sh
python -m pytest -q tests/cluster
python -m orbit_edge.cluster demo
```

The fixture demo registers three independent identities and advances a fake clock to show missed-heartbeat and timeout events.

For independent HTTP testing, start the registry and several temporary agents with unique advertised endpoints, identity database paths and camera IDs. Use the same private enrollment token through the ORBIT_JOIN_TOKEN environment variable:

```sh
python -m orbit_edge.cluster serve --host 127.0.0.1 --port 8765
python -m orbit_edge.cluster agent --head http://127.0.0.1:8765 --endpoint http://127.0.0.1:8766 --identity runtime/a.sqlite3 --camera camera-a --heartbeats 3
```

Repeat the agent command using the same identity file to rejoin; adding `--drain` exercises graceful departure. The agent reports host CPU and RAM and user-supplied camera/providers/model inventory. The advertised origin identifies the future peer transport; no task executor is started by the membership agent.

The version-one endpoint accepts registration with a shared enrollment bearer token and a separate per-node credential in `X-Node-Token`. It returns a new session ID. Heartbeat, drain and remove use the node credential as bearer token with that session ID. Snapshot and membership event reads require the enrollment bearer. Tokens are not returned in snapshots. Keep the SQLite identity database out of Git and in a private local directory.

```json
{
  "node_id": "worker-a",
  "endpoint": "http://127.0.0.1:8766",
  "capabilities": {"cpu_cores": 4, "memory_bytes": 8000000000, "providers": ["cpu"], "models": []},
  "cameras": ["camera-a"],
  "version": 1
}
```

A successful snapshot contains `sequence`, `nodes` (including status, schedulable, last-seen UTC milliseconds and sequence), and `cameras`. Use GET /v1/membership/events?after=N for ordered membership events. When an event cursor has expired, the service returns HTTP 409 and the reader obtains a new snapshot.

At two-second intervals the registry marks a node suspected after one missed heartbeat and offline after three. Offline nodes require re-registration, old session IDs and stale sequences are rejected, and draining nodes never appear schedulable. Removal releases camera/endpoint inventory and a membership slot. Recently removed identities retain credential and session fencing in a separate bounded tombstone cache; once that cache evicts an identity, a subsequent registration is treated as new enrollment. A valid re-registration of a retained removed node starts a new active session if capacity permits. Equivalent HTTP origins (case, default port and trailing slash) are normalized. Membership history is bounded in memory; persistent worker identity survives restart, while replicated Head state and credential lifecycle across Head restart belong to CORE-12. Use the standalone HTTP service on loopback or an isolated approved LAN; integration and TLS deployment are separate planned work.
