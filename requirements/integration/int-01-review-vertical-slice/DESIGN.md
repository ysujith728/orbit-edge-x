# INT-01 — Design and interfaces

| File | Job |
|---|---|
| `orbit_edge/live/worker.py` | One laptop: cameras, detection, tracking, outbox, search |
| `orbit_edge/live/view.py` | Head state: links, arrivals, alerts, search, what-if |
| `orbit_edge/live/http.py` | Head addresses used by workers and the dashboard |
| `orbit_edge/live/demo.py` | The one-computer demonstration |

Message formats are in the [shared contracts](../../../architecture/contracts.md#live-slice-messages-int-01). Workers may connect from the local network only with tokens. Dashboard addresses answer only on the Head's own computer.
