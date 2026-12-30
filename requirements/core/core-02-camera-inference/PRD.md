# CORE-02 — Capture and local object detection

Owner **Bhavith** · reviewer Vignesh · due 2027-01-04 (code merged 2026-12-26) · SORs SOR-04

**Review 1** · [Milestone M03](https://github.com/ysujith728/orbit-edge-x/milestone/3) · [Issue #3](https://github.com/ysujith728/orbit-edge-x/issues/3) · Merged. Real video check pending

## Outcome

Capture and local object detection. Deliver a runnable independently testable module, sample input/output and evidence. The first component implementation accepts fixtures regardless of peer progress.

- Input: Synthetic pixels, prerecorded clip or webcam and detector/profile adapter.
- Output: Frame and DetectionEvent; timing and dropped-frame counters.
- Scope: Create source adapters, bounded frame queue, pluggable lightweight detector (ONNX CPU first; benchmark model before final choice), and normalized box/label/confidence. Separate capture, inference and delivery; no peers required.
- Downstream: C02 fixture -> INT-01, INT-03, INT-04.

**Example.** Laptop A reads phone 1 through CORE-13, finds a person at 91% confidence, and passes the box to CORE-06. The picture never leaves the laptop.

**Chosen detector.** YOLO11n on the CPU, through an interface that lets another model replace it.

## Acceptance

Run fixture detector, consented clip, unavailable webcam, CPU fallback, changing resolution, and queue saturation. Include annotated sample and recorded FPS/latency.

[Design](DESIGN.md) · [Logic](LOGIC.md) · [Test cases](TEST-CASES.md) · [Build notes](BUILD-NOTES.md)
