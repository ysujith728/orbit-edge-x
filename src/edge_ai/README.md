# CORE-02 edge AI setup

The component captures webcam or prerecorded video locally and emits versioned
detection metadata. Frames and model weights are not included in this repository.

## Setup

Use Python 3.11 in a virtual environment, then install the optional runtime:

```sh
python -m pip install -r requirements-edge-ai.txt
```

The first `YoloDetector` initialization asks Ultralytics to resolve its model
name (default `yolo11n.pt`); this can download weights. For repeatable or offline
runs, download an appropriate small YOLO model separately, record its source and
license, and pass its local path to `YoloDetector(model=...)`. The adapter calls
inference with `device="cpu"`. It has not been benchmarked here; no throughput or
accuracy claim is made. Camera availability depends on local permissions and
device drivers.

## Dataset guidance

Use only consented video or a dataset whose license permits the intended use.
Keep raw clips and downloaded weights outside Git. For evaluation, record the
dataset/version, clip identifiers, label format, model/weight checksum, confidence
threshold and hardware. Compare predicted boxes and labels with a documented
labeled subset; this module does not bundle a dataset or claim measured accuracy.

## Minimal use

```python
from src.edge_ai.detector import YoloDetector
from src.edge_ai.inference import InferenceRunner
from src.edge_ai.video_source import open_video

source = open_video("consented-clip.mp4", camera_id="camera-1")
runner = InferenceRunner("worker-1", source, YoloDetector())
try:
    while event := runner.next_event():
        print(event.model_dump(mode="json"))
finally:
    runner.close()
```

For a webcam, use `open_webcam(index=0, camera_id="camera-1")`. File sources
return `None` at end of stream; unavailable devices/files raise
`VideoSourceUnavailable`. `InferenceRunner.last_inference_ms` is a local
per-frame observation and is not part of the shared event schema.
