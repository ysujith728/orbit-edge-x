# CORE-17 — Design

Implementation location: `orbit_edge/pacing/`. It runs and is tested without the other modules.

| Boundary | Design |
|---|---|
| Input | Detections on this laptop, and the wake list from the Head |
| Output | A state (idle, active, waking, on guard or steady) and pictures per second |
| Consumer | INT-01 worker, CORE-09 |
| Shared types | [Communication contracts](../../../architecture/contracts.md) |
