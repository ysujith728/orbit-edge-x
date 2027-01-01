# CORE-02 — Build notes

Status: Standalone acceptance verified; real model run on photographs · owner Bhavith · peer reviewer Vignesh

| Date | Commit / PR | Evidence (command, test, result) | Blocker / next step |
|---|---|---|---|
| 2026-12-19 | — | Specification initialized; implementation pending | Start independent fixture and module skeleton |
| 2026-12-26 | `032b02f` (`feat/core-02-completion`) | Python 3.11.17: `python -m pytest tests/edge_ai -q` — 18 passed; `python -m pytest -q` — 106 passed; Ruff check and format check passed; `git diff --check` passed. OpenCV read frame 1 from a local 464×832 video. Mocked YOLO adapter test verified `device="cpu"`. | No local YOLO weights and network model download unavailable. Actual model inference, FPS/latency from a real model, and annotated output remain pending. |
| 2026-12-30 | [PR #53](https://github.com/ysujith728/orbit-edge-x/pull/53) | First real YOLO11n run, CPU only, on two still photographs sent as 30 FPS local streams. Found 1 bus and 6 people, matching the photographs, at about 220 to 260 ms per picture. Weights SHA-256 begins `0ebbc80d4a76` | Consented clip, annotated sample and labelled accuracy |
| 2027-01-01 | `feature/core-15-visual-search` | YOLO11n on 150 labelled COCO val2017 photographs, CPU: precision 94% and recall 83% for people at least a quarter of the picture height, 90% and 61% for all sizes, 69 ms. Public pedestrian video as one camera: 1,113 records, 0 lost. Details in the [prototype page](../../../review-1/08-prototype.md) | Consented phone clip, 30 pictures counted by hand (#3) |

The queue is bounded (default 8) and drops the oldest pending frame on saturation;
the drop count is exposed by the runner. Queue saturation, FIFO order, changing
resolution, per-frame latency, aggregate FPS, and detector failure propagation
are covered by fixtures. The real video check verifies capture only and is not
evidence of object detections.
