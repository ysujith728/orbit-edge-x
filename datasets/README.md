# Datasets

Local storage directory for ORBIT-EDGE X video benchmarks and camera sequences.

## Source and Catalogue

- **Complete Dataset Catalogue:** See [`docs/datasets.md`](../docs/datasets.md) for verified dataset profiles, official download links, registration requirements, annotation schemas, and licensing terms.
- **Primary Single-Camera Benchmarks:** `MOT17`, `MOT20`, and `DanceTrack` (detection and single-camera tracking only—no cross-camera IDs).
- **Primary Multi-Camera Benchmarks:** `CityFlowV2` (AI City Challenge), `MMPTrack`, and `Wildtrack` (cross-camera tracking and global identity association).

## Local Storage & Preparation

1. Store all downloaded datasets locally inside subdirectories under `datasets/` (for example, `datasets/mot17/`, `datasets/cityflow_v2/`, `datasets/mmptrack/`, `datasets/wildtrack/`).
2. Verify license and non-commercial research restrictions before downloading.
3. Record the dataset version, source URL, selected camera/sequence IDs, and SHA-256 checksum in a local manifest file.
4. Prepare synchronized camera sequences or frame directories according to the preparation steps in [`docs/datasets.md`](../docs/datasets.md).

## Git Policy

**Never commit raw videos, image frames, dataset archives, or large annotation dumps to Git.** Large binary files bloat repository history and violate dataset redistribution restrictions. [`.gitignore`](../.gitignore) excludes `datasets/**` (except this file) along with common video and archive extensions.
