# CORE-13 — Design

Implementation location: `src/edge_ai/phone_stream.py`. It runs and is tested without the other modules.

| Boundary | Design |
|---|---|
| Input | An HTTP, HTTPS or RTSP stream address and a camera ID |
| Output | The newest `Frame`, plus status, FPS, skipped frames and reconnect count |
| Consumer | CORE-02 detection, INT-01 |
| Shared types | [Communication contracts](../../../architecture/contracts.md) |
