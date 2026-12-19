# CORE-02 — Design

Implementation location: `orbit_edge/analytics/capture/`. Own this path and expose a typed, fixture-testable interface. Keep runtime adapters separable from core decision/data transformations.

| Boundary | Design |
|---|---|
| Input | Synthetic pixels, prerecorded clip or webcam and detector/profile adapter |
| Output | Frame and DetectionEvent; timing and dropped-frame counters |
| Consumer | C02 fixture -> INT-01, INT-03, INT-04 |
| Shared types | [Communication contracts](../../../architecture/contracts.md) |

Create source adapters, bounded frame queue, pluggable lightweight detector (ONNX CPU first; benchmark model before final choice), and normalized box/label/confidence. Separate capture, inference and delivery; no peers required.

Unit tests may use deterministic fixture inputs or isolated local dependencies; the integration core verifies the real surrounding service.
