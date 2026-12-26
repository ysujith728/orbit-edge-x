# CORE-02 — Build notes

Status: Standalone implementation and fixture acceptance verified; real YOLO runtime evidence pending · owner Bhavith · peer reviewer Vignesh

| Date | Commit / PR | Evidence (command, test, result) | Blocker / next step |
|---|---|---|---|
| 2026-12-19 | — | Specification initialized; implementation pending | Start independent fixture and module skeleton |
| 2026-12-26 | `032b02f` (`feat/core-02-completion`) | Python 3.11.17: `python -m pytest tests/edge_ai -q` — 18 passed; `python -m pytest -q` — 106 passed; Ruff check and format check passed; `git diff --check` passed. OpenCV read frame 1 from a local 464×832 video. Mocked YOLO adapter test verified `device="cpu"`. | No local YOLO weights and network model download unavailable. Actual model inference, FPS/latency from a real model, and annotated output remain pending. |

The queue is bounded (default 8) and drops the oldest pending frame on saturation;
the drop count is exposed by the runner. Queue saturation, FIFO order, changing
resolution, per-frame latency, aggregate FPS, and detector failure propagation
are covered by fixtures. The real video check verifies capture only and is not
evidence of object detections.
