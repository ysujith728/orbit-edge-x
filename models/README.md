# Model Files

Local storage directory for pretrained neural-network weights and exported inference artifacts used by ORBIT-EDGE X Worker Nodes.

## Required Model Types

1. **Object Detection:** Lightweight real-time detectors for person/vehicle bounding boxes—such as **Ultralytics YOLO** (exported to `.pt` / `.onnx`) or **YOLOX** (Apache-2.0 alternative).
2. **Appearance Feature Extraction (Re-ID):** Lightweight person/vehicle re-identification embeddings—primarily **OSNet** via **Torchreid** (`osnet_x0_25`, `osnet_x1_0`) exported to ONNX for CPU/GPU execution.
3. **Optional / Future Extensions:** Lightweight tabular resource predictors (`scikit-learn` / `XGBoost` serialized artifacts) trained locally on cluster telemetry traces.

*(Local single-camera tracking via **ByteTrack** is algorithmic/Kalman-based and does not require separate pretrained weights.)*

## Official Model Sources & Obtaining Weights

- **Resource & Setup Guide:** [`docs/resources.md`](../docs/resources.md#4-computer-vision-and-ai)
- **Model Papers & Technical Context:** [`docs/research-papers.md`](../docs/research-papers.md)
- Obtain weights **only** from official upstream sources:
  - Ultralytics YOLO weights download automatically via the `ultralytics` package or official Ultralytics GitHub releases ([docs.ultralytics.com](https://docs.ultralytics.com/)).
  - YOLOX checkpoints from [github.com/Megvii-BaseDetection/YOLOX](https://github.com/Megvii-BaseDetection/YOLOX).
  - OSNet pretrained weights via `torchreid` ([github.com/KaiyangZhou/deep-person-reid](https://github.com/KaiyangZhou/deep-person-reid)).
- Export PyTorch checkpoints to `.onnx` locally for **ONNX Runtime** acceleration on CPU-only laptops.

## Local Storage Convention

Organize downloaded and exported weights locally under `models/` (untracked by Git):

```text
models/
├── README.md
├── detectors/      # e.g., yolov8n.pt, yolov8n.onnx, yolox_s.onnx
└── reid/           # e.g., osnet_x0_25.pth, osnet_x0_25.onnx
```

## License Verification & Git Policy

- **Verify Licenses Before Use or Redistribution:** Note that **Ultralytics YOLO** is licensed under **AGPL-3.0**, whereas **YOLOX** (`Apache-2.0`), **OSNet/Torchreid** (`MIT`), and **ONNX Runtime** (`MIT`) use permissive licenses. Check model-zoo and dataset-pretraining license terms before redistributing weights.
- **Never Commit Model Weights to Git:** [`.gitignore`](../.gitignore) excludes `models/**` (except this file) and `*.pt`, `*.pth`, `*.onnx`, `*.engine`, and `*.weights` to keep the repository lightweight and license-compliant.
