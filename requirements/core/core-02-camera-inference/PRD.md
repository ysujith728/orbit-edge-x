# CORE-02 — Capture and local object detection

Owner **Bhavith** · reviewer Vignesh · due 2026-12-27 · SORs SOR-04

## Outcome

Capture and local object detection. Deliver a runnable independently testable module, sample input/output and evidence. The first component implementation accepts fixtures regardless of peer progress.

- Input: Synthetic pixels, prerecorded clip or webcam and detector/profile adapter.
- Output: Frame and DetectionEvent; timing and dropped-frame counters.
- Scope: Create source adapters, bounded frame queue, pluggable lightweight detector (ONNX CPU first; benchmark model before final choice), and normalized box/label/confidence. Separate capture, inference and delivery; no peers required.
- Downstream: C02 fixture -> INT-01, INT-03, INT-04.

## Acceptance

Run fixture detector, consented clip, unavailable webcam, CPU fallback, changing resolution, and queue saturation. Include annotated sample and recorded FPS/latency.

[Design](DESIGN.md) · [Logic](LOGIC.md) · [Test cases](TEST-CASES.md) · [Build notes](BUILD-NOTES.md)
