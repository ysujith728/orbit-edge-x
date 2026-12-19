# CORE-02 — Processing logic

1. Validate synthetic pixels, prerecorded clip or webcam and detector/profile adapter. Reject malformed or unsupported versions without corrupting existing state.
2. Create source adapters, bounded frame queue, pluggable lightweight detector (ONNX CPU first; benchmark model before final choice), and normalized box/label/confidence. Separate capture, inference and delivery; no peers required.
3. Produce frame and detectionevent; timing and dropped-frame counters with identity, timing and clear status as applicable.
4. Record component observations and errors for downstream acceptance. Return explicit unavailable/rejected outcomes for applicable failures.
