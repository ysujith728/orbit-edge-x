# CORE-02 — Build notes

Status: Standalone acceptance verified; real model run on a recorded clip; phone video with people and labelled accuracy pending · owner Bhavith · peer reviewer Vignesh

| Date | Commit / PR | Evidence (command, test, result) | Blocker / next step |
|---|---|---|---|
| 2026-12-19 | — | Specification initialized; implementation pending | Start independent fixture and module skeleton |
| 2026-12-26 | `032b02f` (`feat/core-02-completion`) | Python 3.11.17: `python -m pytest tests/edge_ai -q` — 18 passed; `python -m pytest -q` — 106 passed; Ruff check and format check passed; `git diff --check` passed. OpenCV read frame 1 from a local 464×832 video. Mocked YOLO adapter test verified `device="cpu"`. | No local YOLO weights and network model download unavailable. Actual model inference, FPS/latency from a real model, and annotated output remain pending. |
| 2026-12-30 | [PR #53](https://github.com/ysujith728/orbit-edge-x/pull/53) | First real YOLO11n run, CPU only, on two still photographs sent as 30 FPS local streams. Found 1 bus and 6 people, matching the photographs, at about 220 to 260 ms per picture. Weights SHA-256 begins `0ebbc80d4a76` | Consented clip, annotated sample and labelled accuracy |
| 2027-01-01 | `ddc1d6a` ([PR #80](https://github.com/ysujith728/orbit-edge-x/pull/80)) | Real YOLO11n on the CPU through the merged pipeline: 199 of 199 clip frames, no failures, median 30.8 ms inference, 30.2 FPS capture to event. Details below | Phone clip with consenting people, 30 hand-counted pictures, 10-minute live worker, dim and far runs, Vignesh's review |
| 2027-01-01 | `feature/core-15-visual-search` | YOLO11n on 150 labelled COCO val2017 photographs, CPU: precision 94% and recall 83% for people at least a quarter of the picture height, 90% and 61% for all sizes, 69 ms. Public pedestrian video as one camera: 1,113 records, 0 lost. Details in the [prototype page](../../../review-1/08-prototype.md) | Consented phone clip, 30 pictures counted by hand (#3) |

The queue is bounded (default 8) and drops the oldest pending frame on saturation;
the drop count is exposed by the runner. Queue saturation, FIFO order, changing
resolution, per-frame latency, aggregate FPS, and detector failure propagation
are covered by fixtures. The 2026-12-26 video check verified capture only.

## Real-model run, 2027-01-01

Everything in this section is measured with real weights. Nothing is mocked.

| Item | Value |
|---|---|
| Weights | `yolo11n.pt`, 5,613,764 bytes, from the [official Ultralytics v8.3.0 assets](https://github.com/ultralytics/assets/releases/download/v8.3.0/yolo11n.pt) |
| Weights SHA-256 | `0ebbc80d4a7680d14987a577cd21342b65ecfd94632bd9a8da63ae6417644ee1` |
| Computer | Apple M4, 10 cores, 16 GB, macOS 26.7.1 |
| Software | Python 3.11.17, torch 2.16.0, ultralytics 8.4.253, OpenCV 5.1.0 |
| Device | `cpu`, read back from the predictor. Apple MPS was present and not used; no CUDA |
| Clip | 199 frames, 464×832, about 6.7 s. Shows a robot car and hands. SHA-256 begins `802068cb9b91` |
| Settings | Confidence 0.4 (the live worker default), image size 640 |

| Measurement, confidence 0.4 | Mean | Median | 95th percentile | Maximum |
|---|---|---|---|---|
| Inference, all 199 frames (ms) | 32.85 | 30.82 | 41.45 | 140.63 (first frame) |
| Inference after the first frame (ms) | 32.30 | 30.81 | 40.48 | 53.31 |
| Frame read (ms) | 0.22 | 0.18 | 0.26 | 5.96 |
| Capture to event (ms) | 33.08 | 31.01 | 41.66 | 146.62 |

Throughput was 30.23 FPS from capture to event, and 27.65 FPS including drawing
and saving the annotated video. Inference time is `last_inference_ms`: YOLO with
its own resizing, plus event validation. A file has no camera or network delay,
so this is not the delay of a live phone.

**Detections.** 193 of 199 frames had at least one: 276 `person` (0.40 to 0.88)
and 17 `bicycle` (0.41 to 0.67). The `person` boxes in the inspected sample are
hands. No bicycle is in the clip, so those 17 are wrong. A repeat at 0.25 gave
387 `person`, 54 `bicycle`, 3 `bus` and 1 `cell phone`. This run proves that the
pipeline works; it is not evidence of accuracy at finding people.

The issue's `yolo predict` command at 0.4 gave the same totals, 276 and 17.
Every event passed `shared/detection.py` after a JSON round trip, and every box
was inside its picture. Sample event, frame 178:

```json
{"node_id": "core02-evidence", "camera_id": "demo", "frame_seq": 178, "synthetic": false, "schema_version": 1,
 "detections": [
  {"label": "person", "class_id": 0, "confidence": 0.8754, "bbox_xyxy": [67.26, 542.64, 462.87, 831.54]},
  {"label": "person", "class_id": 0, "confidence": 0.4934, "bbox_xyxy": [100.45, 0.17, 463.06, 172.59]}]}
```

(`event_id` and `captured_at_ms` omitted, numbers rounded.)

| C02-T02 item | Observed with the real model or device | Fixture test |
|---|---|---|
| Fixture detector | — | `test_inference.py` |
| Clip | 199 frames, above | `test_video_source.py` |
| Unavailable webcam | Index 99: `VideoSourceUnavailable` | `test_unavailable_source_is_explicit` |
| CPU | Ran on `cpu` with MPS present | `test_yolo_adapter_requests_cpu_and_maps_detection` |
| Changing resolution | Real frames alternated between 464×832 and 232×416 by resizing; all 6 gave valid events | `test_source_keeps_each_frames_current_resolution` |
| Queue saturation | 8 captured, capacity 3: 5 dropped, frames 6, 7, 8 inferred in order | `test_bounded_queue_drops_oldest_and_keeps_remaining_frame_order` |

Reproduce from the repository root, with the output folder outside it:

```sh
python -m pip install -r requirements-dev.txt -r requirements-edge-ai.txt
python -m experiments.core02_real_video --clip CLIP.mp4 --model WEIGHTS/yolo11n.pt --confidence 0.4 --output OUTPUT
yolo predict model=WEIGHTS/yolo11n.pt source=CLIP.mp4 device=cpu conf=0.4 save=True project=OUTPUT
```

`OUTPUT` receives `report.json`, `events.jsonl`, `annotated.jpg` and
`annotated.mp4`. Bhavith keeps these and the weights in
`~/Documents/orbit-edge-evidence/core-02/`, outside Git. The webcam check can
make macOS ask for camera permission; it opens no camera.

Tests on the same computer: `tests/edge_ai` 28 passed; all of `tests` 236 passed
(run as four parallel parts); `unittest discover` 8 passed; `python -m orbit_edge
demo` and `git diff --check` passed. Ruff passes on the CORE-02 files. It still
reports two lint errors in `src/edge_ai/phone_stream.py` (CORE-13), which this
change does not touch.

## Field check: tool ready, no physical result yet

No phone run, clip of people or hand count has been recorded. The tool below was
only rehearsed with a generated stream and placeholder labels; those numbers are
not evidence. Use a separate output folder, outside Git, for each condition:
`normal`, `dim` and `far`.

```sh
python -m orbit_edge.live check --camera phone-1=http://PHONE_IP:8080/video
python -m experiments.core02_field_check pick --clip CLIP.mp4 --condition normal --output OUTPUT/normal
python -m experiments.core02_field_check label --output OUTPUT/normal
python -m experiments.core02_field_check score --model WEIGHTS/yolo11n.pt --output OUTPUT/normal
python -m experiments.core02_field_check live --camera http://PHONE_IP:8080/video --phone "MODEL" --condition normal --model WEIGHTS/yolo11n.pt --output OUTPUT/normal
```

- `pick` takes 30 pictures, one at random from each thirtieth of the clip, and
  saves their numbers before YOLO runs. Label them before running YOLO on the clip.
- `label` is done by a person, who draws a box around the visible part of everyone.
- `score` matches each `person` box to at most one labelled person, highest
  confidence first, at an overlap (IoU) of 0.5 or more. A second box on the same
  person counts as false. Recall is found / people; precision is found / boxes.
- `live` starts the normal Head and worker for 10 minutes. Camera FPS comes from
  all frames received. `inference_ms` is sampled from the worker's status line
  every 5 seconds, not for every frame. The live source keeps only the newest
  frame, so skipped frames are reported in place of a queue drop count.
