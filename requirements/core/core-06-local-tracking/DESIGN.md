# CORE-06 — Design

Implementation location: `orbit_edge/analytics/tracking/`. Own this path and expose a typed, fixture-testable interface. Keep runtime adapters separable from core decision/data transformations.

| Boundary | Design |
|---|---|
| Input | Fixture detections per frame with timestamps and optional labeled clip |
| Output | TrackEvent, track lifecycle and ID metrics |
| Consumer | C06 fixture -> INT-03 |
| Shared types | [Communication contracts](../../../architecture/contracts.md) |

Start with IoU/centroid association and motion prediction; deterministic matching with thresholds. Maintain per-camera track state, age unmatched tracks, and emit track exits. Use stored fixture detections until C02 is integrated.

Unit tests may use deterministic fixture inputs or isolated local dependencies; the integration core verifies the real surrounding service.
