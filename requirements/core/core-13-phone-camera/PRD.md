# CORE-13 — Phone cameras as live streams

Owner **Sujith** · suggested reviewer Bhavith · due 2027-01-04 · SORs SOR-18

**Review 1** · [Milestone M03](https://github.com/ysujith728/orbit-edge-x/milestone/3) · [Issue #42](https://github.com/ysujith728/orbit-edge-x/issues/42) · Merged. Physical phone pending

## Outcome

A phone with an IP camera app becomes a continuous camera that a laptop reads over Wi-Fi.

**Example.** YOLO needs 0.2 s per picture but the phone sends 30 per second. The laptop always analyses the newest picture and counts the ones it skipped, so the view never falls behind.

- Input: An HTTP, HTTPS or RTSP stream address and a camera ID.
- Output: The newest `Frame`, plus status, FPS, skipped frames and reconnect count.
- Used by: CORE-02 detection, INT-01.

[Design](DESIGN.md) · [Logic](LOGIC.md) · [Test cases](TEST-CASES.md) · [Build notes](BUILD-NOTES.md)
