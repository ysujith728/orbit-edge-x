# CORE-06 local tracking

`LocalTracker` consumes validated per-frame pixel detections and produces the
existing CORE-05 `TrackEvent` contract. It runs without a camera, detector,
CORE-02 service, or CORE-05 service; tests use deterministic fixture detections.

```python
from orbit_edge.analytics.tracking import DetectionFrame, LocalTracker
from shared.detection import Detection

tracker = LocalTracker()
result = tracker.update(
    DetectionFrame(
        node_id="node-1",
        camera_id="camera-1",
        frame_seq=1,
        timestamp_ms=1000,
        width=640,
        height=480,
        source_id="clip-1",
        detections=(
            Detection(label="person", bbox_xyxy=(10, 20, 80, 180), confidence=0.9),
        ),
        synthetic=True,
    )
)
print(result.events[0].model_dump(mode="json"))
```

## Association and lifecycle

Boxes are normalized by frame width and height at the TrackEvent boundary.
Candidate pairs must share a label and qualify by predicted-box IoU or
normalized centroid distance. A constant-velocity center prediction feeds a
weighted IoU/distance cost; sorted greedy matching gives stable tie handling
and one-to-one assignments. Unmatched detections receive monotonically
numbered IDs within a camera source. Tracks expire after `max_missed_frames`
or `max_age_ms` and produce `TrackExit` lifecycle records. Changing `source_id`
ends active tracks and resets numbering for that node/camera. State is isolated
by node and camera; there is no cross-camera re-identification.

Defaults are IoU threshold `0.05`, centroid distance `0.18` in normalized image
coordinates, two missed frames, 2000 ms maximum age, and motion smoothing alpha
`0.5`. Frame sequence must strictly increase, and timestamps must not move
backwards. Frame dimensions are required because CORE-02 DetectionEvent boxes
are pixel-space and do not carry dimensions. Version 1 DetectionEvent is
accepted by `DetectionFrame.from_detection_event`.

## Fixture metric

`crossing_fixture()` provides five synthetic frames of two labeled, same-class
objects crossing in one camera. `evaluate_crossing_fixture()` runs the tracker
and compares output IDs with those labels. The ID-switch rate is switches
divided by observed consecutive identity transitions; the report also includes
observation, transition, and switch counts. This is a small deterministic unit
fixture, not a real-camera accuracy or performance claim.

Run it with:

```sh
python -c 'from orbit_edge.analytics.tracking import evaluate_crossing_fixture; print(evaluate_crossing_fixture())'
```

For all edge cases and the handover consumer check, run
`python -m pytest tests/tracking tests/handover` from the repository root.
