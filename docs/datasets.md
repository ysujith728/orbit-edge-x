# Dataset Catalogue and Preparation Guide

> **Policy Reminder:** Never commit raw video files, image frames, dataset archives (`.zip`, `.tar`, `.gz`, `.mp4`, `.avi`), or ground-truth files into Git. All datasets must reside locally under `datasets/` (excluded by [`.gitignore`](../.gitignore)). See [`datasets/README.md`](../datasets/README.md) for the quick-start checklist.

---

## 1. Dataset Overview and Selection Rationale

**ORBIT-EDGE X** evaluates two distinct computer-vision capabilities on distributed laptop edge nodes:

1. **Single-Camera Object Detection & Tracking:** Measures per-worker inference throughput (FPS), resource usage, adaptive inference trade-offs, and within-camera tracking quality (MOTA, HOTA, IDF1).
2. **Cross-Camera Multi-Target Tracking & Global Identity Association:** Measures collaborative tracking across multiple Worker Nodes using compact metadata and appearance embeddings (cross-camera IDF1, ID switches, bandwidth savings vs raw video streaming).

> [!WARNING]
> **Critical Distinction:** Standard single-camera Multi-Object Tracking (MOT) datasets (**MOT17**, **MOT20**, **DanceTrack**) do **not** contain cross-camera identity labels. They must be used exclusively for per-worker detection/tracking benchmarking and synthetic heterogeneous load generation. Cross-camera global identity evaluation requires dedicated multi-camera datasets (**CityFlowV2**, **MMPTrack**, or **Wildtrack**).

### Quick Comparison Matrix

| Dataset | Domain | Camera Setup | Detection / 1-Cam MOT | Cross-Camera Tracking | License / Restrictions | Registration Required | Priority for ORBIT-EDGE X |
|---|---|---|---|---|---|---|---|
| **CityFlow / CityFlowV2** | Traffic / Vehicles | 46 cameras, 16 intersections (U.S. city) | Yes | **Yes** | Non-commercial research (AI City Challenge License); privacy redacted | Account needed for challenge evaluation portals; historical downloads accessible via challenge site | **Core (Primary Multi-Camera)** |
| **MMPTrack** | Indoor People (5 scenes) | 23 synchronized cameras across 5 environments | Yes | **Yes** | Research purposes only (Microsoft Research data license; participant releases signed) | No formal application noted on workshop page; click-through/license terms apply | **Recommended (Multi-Camera People)** |
| **Wildtrack** | Outdoor Pedestrians | 7 static overlapping HD cameras (ETH Zurich) | Yes | **Yes** | Non-commercial academic research (EPFL CVLab terms) | Direct download / Academic Torrents | **Recommended (Lightweight Multi-Camera)** |
| **MOT17** | Outdoor/Indoor Pedestrians | 14 single-camera sequences (7 train, 7 test) | **Yes** | No | CC BY-NC-SA 3.0 (non-commercial research) | Registration required on MOTChallenge for submission/full portal | **Core (Single-Camera Baseline)** |
| **MOT20** | High-Density Crowds | 8 single-camera sequences (4 train, 4 test) | **Yes** | No | CC BY-NC-SA 3.0 (non-commercial research) | Registration required on MOTChallenge for submission | **Recommended (Stress Testing)** |
| **DanceTrack** | Uniform Appearance / Complex Motion | 100 single-camera videos | **Yes** | No | Annotations: CC BY 4.0; Videos: non-commercial research only | Direct via GitHub/Hugging Face; CodaBench for test eval | **Optional (Motion/Occlusion Stress)** |
| **Market-1501** | Person Re-ID (Cropped Images) | 6 cameras (cropped bounding boxes, no full video) | No (crops only) | Re-ID matching only | Academic & research use (Tsinghua University terms) | Direct/academic request mirrors | **Optional (Re-ID Pretraining/Eval)** |
| **DukeMTMC / DukeMTMC-reID** | Surveillance Pedestrians | 8 cameras | Retracted | Retracted | **Retracted by authors (2019)** due to unconsented surveillance ethics/privacy | Unavailable officially | **Do Not Use** |

---

## 2. Detailed Dataset Profiles

### 2.1 CityFlow / CityFlowV2 (NVIDIA AI City Challenge)

1. **Dataset name:** CityFlow / CityFlowV2 (AI City Challenge Track 1: City-Scale Multi-Camera Vehicle Tracking)
2. **Official website or hosting page:** [aicitychallenge.org](https://www.aicitychallenge.org/) (Reference paper: Tang et al., CVPR 2019, [DOI: 10.1109/CVPR.2019.00900](https://doi.org/10.1109/CVPR.2019.00900))
3. **Direct download or access instructions:** Historical AI City Challenge dataset archives are linked through the official AI City Challenge portal ([aicitychallenge.org](https://www.aicitychallenge.org/)). Per official challenge updates, password protection and manual request forms have been removed for main historical datasets, though accessing evaluation servers requires registering an account with a valid institutional/organizational email address.
4. **Dataset purpose:** City-scale multi-target multi-camera vehicle tracking (MTMCT), vehicle re-identification, and traffic analytics across overlapping and non-overlapping camera views.
5. **Tracking capability:** Supports **object detection**, **single-camera tracking**, and **cross-camera tracking** with global vehicle IDs.
6. **Available annotations:**
   - Manually annotated bounding boxes (~313,931 boxes in CityFlowV2 across 880 unique vehicle identities traversing at least 2 cameras).
   - Space-delimited per-camera ground-truth tracking files (`<camera_id> <obj_id> <frame_id> <xmin> <ymin> <width> <height> <xworld> <yworld>`).
   - Camera intrinsic/extrinsic calibration parameters and GPS/world-coordinate mappings.
7. **Dataset size:** ~3.58 hours (215.03 minutes) of HD video across 46 cameras and 16 intersections, split into 6 scenes (3 train, 2 val, 1 test); raw video/benchmark archives typically span ~15–16+ GB depending on bundled splits.
8. **License and usage restrictions:** Strictly **non-commercial research, benchmarking, and educational use** under the AI City Challenge Data License Agreement. Faces and license plates are blurred/redacted for privacy.
9. **Registration / application required:** Challenge portal account (institutional/non-commercial domain) required for evaluation server submissions; historical dataset pages provide direct access links upon accepting license terms.
10. **Recommended use within ORBIT-EDGE X:** **Primary multi-camera benchmark.** Assign 2–4 synchronized camera feeds from a single scene (e.g., 1 intersection or adjacent cameras) to separate Worker laptops to evaluate cross-camera vehicle Re-ID, spatial-temporal arrival prediction, and bandwidth savings vs streaming raw HD feeds.

---

### 2.2 MMPTrack (Multi-camera Multiple People Tracking)

1. **Dataset name:** MMPTrack (*Large-scale Densely Annotated Multi-camera Multiple People Tracking Benchmark*, Microsoft Research)
2. **Official website or hosting page:** [iccv2021-mmp.github.io/subpage/dataset.html](https://iccv2021-mmp.github.io/subpage/dataset.html) (Paper: [arXiv:2111.15157](https://arxiv.org/abs/2111.15157))
3. **Direct download or access instructions:** Download instructions and split links are published on the official [MMP-Tracking dataset page](https://iccv2021-mmp.github.io/subpage/dataset.html).
4. **Dataset purpose:** Dense indoor multi-camera person tracking under heavy occlusion across 5 realistic indoor settings (retail, lobby, industry, cafe, office).
5. **Tracking capability:** Supports **object detection**, **single-camera tracking**, and **cross-camera tracking** with unified person IDs.
6. **Available annotations:**
   - Per-frame 2D person bounding boxes and global identity IDs (`rgb_[frameid]_[cameraid].json`).
   - Top-down world-coordinate footpoint locations (`topdown_[frame_id].csv`).
   - Full pinhole intrinsic and extrinsic camera calibration files.
7. **Dataset size:** ~6.5 hours of total synchronized footage (~5 h train, ~1.5 h val) across 23 cameras, over 2.9 million frames at `640×320` resolution (15 FPS). Exact compressed archive byte size is not officially itemized on a single file listing (multi-gigabyte across all 5 environments).
8. **License and usage restrictions:** Restricted to **non-commercial research purposes** under Microsoft Research dataset terms. Notably, participants signed explicit consent releases permitting research distribution.
9. **Registration / application required:** No complex vetting form documented; requires agreeing to Microsoft Research dataset usage terms on download.
10. **Recommended use within ORBIT-EDGE X:** **Recommended primary dataset for person-centric multi-camera analytics.** Because frames are `640×320` at 15 FPS and ethically consented, subsets of 1–2 indoor scenes are ideal for lightweight multi-laptop CPU testing and `OSNet` person Re-ID evaluation.

---

### 2.3 Wildtrack (EPFL)

1. **Dataset name:** Wildtrack (Seven-Camera HD Multi-Camera Pedestrian Dataset)
2. **Official website or hosting page:** [epfl.ch/labs/cvlab/data/wildtrack](https://www.epfl.ch/labs/cvlab/data/wildtrack/) and official toolkit [github.com/Chavdarova/WILDTRACK-toolkit](https://github.com/Chavdarova/WILDTRACK-toolkit)
3. **Direct download or access instructions:** Accessible from the EPFL CVLab Wildtrack project page and Academic Torrents mirrors referenced by CVLab.
4. **Dataset purpose:** Multi-camera pedestrian detection and cross-camera tracking in a dense, unscripted outdoor plaza (ETH Zurich main building).
5. **Tracking capability:** Supports **object detection**, **single-camera tracking**, and **cross-camera tracking** across overlapping views.
6. **Available annotations:**
   - 7 synchronized streams with 400 annotated frames per camera (sampled at 2 FPS), yielding >40,000 bounding boxes for >300 unique individuals.
   - Precise intrinsic/extrinsic camera calibration and 3D ground-plane grid annotations.
7. **Dataset size:** Full uncompressed 60 FPS video/data spans ~62 GB; extracted annotated frame subsets typically occupy ~10 GB.
8. **License and usage restrictions:** Provided by EPFL CVLab for **non-commercial academic research use** (note: third-party mirrors sometimes label subsets CC BY 4.0, so verify the original EPFL CVLab terms before redistribution; contains unscripted public pedestrians, so do not redistribute raw footage in the repo).
9. **Registration / application required:** Direct download from EPFL / Academic Torrents (no formal approval gate).
10. **Recommended use within ORBIT-EDGE X:** **Lightweight overlapping-FOV multi-camera testbed.** Use 2–4 camera streams to validate cross-camera geometric + appearance association when cameras share overlapping ground planes.

---

### 2.4 MOT17 (Multiple Object Tracking 17)

1. **Dataset name:** MOT17
2. **Official website or hosting page:** [motchallenge.net/data/MOT17](https://motchallenge.net/data/MOT17/)
3. **Direct download or access instructions:** Download directly from [motchallenge.net/data/MOT17](https://motchallenge.net/data/MOT17/).
4. **Dataset purpose:** Standardized benchmark for single-camera pedestrian detection and multi-object tracking under varying camera motion, viewpoints, and lighting.
5. **Tracking capability:** Supports **object detection** and **single-camera tracking** only. **Does not support cross-camera tracking.**
6. **Available annotations:** MOTChallenge CSV/text format (`gt.txt`: `[frame, id, bb_left, bb_top, width, height, conf, class, visibility]`) plus public detections (DPM, Faster R-CNN, SDP) for 7 training sequences; 7 test sequences have hidden ground truth evaluated via the MOTChallenge server.
7. **Dataset size:** ~5.46 GB compressed archive.
8. **License and usage restrictions:** **CC BY-NC-SA 3.0** (non-commercial research and educational use).
9. **Registration / application required:** Direct download available; MOTChallenge account registration is required only for submitting test-set results.
10. **Recommended use within ORBIT-EDGE X:** **Core single-camera baseline.** Use training sequences (e.g., `MOT17-02`, `MOT17-04`, `MOT17-09`) to benchmark `YOLO + ByteTrack` FPS, CPU/RAM cost, adaptive inference (frame rate/resolution scaling), and TrackEval metrics (`HOTA`, `IDF1`, `MOTA`) on individual laptops before enabling cross-camera metadata exchange.

---

### 2.5 MOT20 (Multiple Object Tracking 20)

1. **Dataset name:** MOT20
2. **Official website or hosting page:** [motchallenge.net/data/MOT20](https://motchallenge.net/data/MOT20/) (Paper: [arXiv:2003.09003](https://arxiv.org/abs/2003.09003))
3. **Direct download or access instructions:** Download via [motchallenge.net](https://motchallenge.net/).
4. **Dataset purpose:** Evaluates single-camera multi-object tracking under extreme pedestrian crowd density (up to 246 pedestrians per frame).
5. **Tracking capability:** Supports **object detection** and **single-camera tracking** only. **Does not support cross-camera tracking.**
6. **Available annotations:** Standard MOTChallenge `gt.txt` and public `det.txt` across 8 sequences (4 train, 4 test).
7. **Dataset size:** ~15–20 GB raw/full archives (varies by split/packaging; individual training sequences are smaller).
8. **License and usage restrictions:** **CC BY-NC-SA 3.0** (non-commercial research only).
9. **Registration / application required:** MOTChallenge registration required for test evaluation submissions.
10. **Recommended use within ORBIT-EDGE X:** **High-load stress testing.** Simulates sudden bursts in object count per frame to trigger Worker CPU/queue saturation, predictive resource warnings, adaptive inference degradation, and task offloading experiments.

---

### 2.6 DanceTrack

1. **Dataset name:** DanceTrack
2. **Official website or hosting page:** [github.com/DanceTrack](https://github.com/DanceTrack) (Paper: Sun et al., CVPR 2022, [arXiv:2111.14690](https://arxiv.org/abs/2111.14690))
3. **Direct download or access instructions:** Official download links (Hugging Face `noahcao/dancetrack` and drive mirrors) are listed in the [DanceTrack GitHub repository](https://github.com/DanceTrack).
4. **Dataset purpose:** Evaluates tracking when subjects share highly uniform appearance and exhibit rapid, non-linear motion and frequent crossovers.
5. **Tracking capability:** Supports **object detection** and **single-camera tracking** only. **Does not support cross-camera tracking.**
6. **Available annotations:** Bounding boxes and tracking IDs (`gt.txt` format) across 40 train and 25 validation videos (~105,000 frames total across 100 videos; 35 test videos have private labels evaluated on CodaBench).
7. **Dataset size:** Multi-gigabyte video/frame archive (exact single-file zip size depends on train/val/test split selected; not unified as one size figure).
8. **License and usage restrictions:** Annotations are **CC BY 4.0**; underlying internet-sourced videos are restricted strictly to **non-commercial research purposes**.
9. **Registration / application required:** Direct download for train/val; CodaBench account needed for test-split evaluation.
10. **Recommended use within ORBIT-EDGE X:** **Optional tracking robustness test.** Useful for testing whether adaptive frame-rate reduction harms motion-based `ByteTrack` association when targets move rapidly.

---

### 2.7 Market-1501 (Supplementary Re-ID Benchmark) & DukeMTMC Warning

- **Market-1501:** Cropped person Re-ID benchmark from 6 cameras at Tsinghua University (academic/research use only; no raw video streams). Useful strictly for benchmarking `OSNet` embedding accuracy and inference latency on laptop CPUs, **not** for end-to-end video pipeline replay.
- **DukeMTMC / DukeMTMC-reID (Do Not Use):** Retracted by its creators in 2019 due to privacy and consent concerns. Do **not** download, cite as a primary evaluation benchmark, or include DukeMTMC data in ORBIT-EDGE X experiments.

---

## 3. Recommended Phased Dataset Strategy

1. **Stage 1 — Pipeline Bring-up (Single-Camera Calibration):** Download **1–2 sequences from MOT17** (e.g., `MOT17-02`, `MOT17-04`) to verify OpenCV decoding, YOLO detection, ByteTrack tracking, and TrackEval scoring on a single laptop.
2. **Stage 2 — Core Multi-Camera Cluster Demo:** Download **1 scene (2–4 synchronized cameras) from CityFlowV2** (for vehicle tracking) or **1 indoor scene from MMPTrack / 3 cameras from Wildtrack** (for person tracking). Replay one camera feed per Worker laptop over the LAN.
3. **Stage 3 — Stress & Adaptive Inference Experiments:** Replay **MOT20** crowded frames (or high-bitrate CityFlowV2 streams) on constrained Worker laptops to induce realistic CPU/memory pressure and measure adaptive resolution/FPS trade-offs.

---

## 4. Local Directory Organization and Preparation

All downloaded data must live inside `datasets/` on each laptop (or on the Head/replay host when streaming over LAN) and stay **untracked by Git**.

### Recommended Local Folder Structure

```text
datasets/
├── README.md                 # Tracked in Git (concise instructions)
├── manifests/                # Optional small JSON/YAML metadata (no binaries; track only if approved)
├── mot17/                    # Ignored by Git
│   ├── train/
│   │   ├── MOT17-02-FRCNN/
│   │   └── MOT17-04-FRCNN/
│   └── manifest.txt          # Local record of source URL, date, checksum
├── cityflow_v2/              # Ignored by Git
│   ├── train/
│   │   └── S01/
│   │       ├── c001/         # Assigned to Worker 1
│   │       ├── c002/         # Assigned to Worker 2
│   │       └── c003/         # Assigned to Worker 3
│   └── calibration/
├── mmptrack/                 # Ignored by Git
│   └── retail_0/
└── wildtrack/                # Ignored by Git
    └── Image_subsets/
```

### Preparation Steps

1. **Verify license compliance** before downloading; ensure all team members use datasets solely for non-commercial academic/research work.
2. **Download outside Git or directly into `datasets/<dataset_name>/`** and record SHA-256 checksums locally.
3. **Normalize into reproducible playback streams:**
   - For frame-sequence datasets (`MOT17`, `Wildtrack`, `MMPTrack`), either read image sequences deterministically at a fixed target FPS (e.g., 10–15 FPS) or transcode a local working MP4 copy (excluded from Git via `*.mp4`) so all Worker laptops replay synchronized timestamps.
   - Document the exact camera topology JSON (adjacent cameras, minimum/maximum transit times between camera pairs) in the experiment configuration before running cross-camera association.
4. **Verify `.gitignore` protection before every commit:**
   - [`.gitignore`](../.gitignore) already excludes `datasets/**` (while keeping `!datasets/README.md`) as well as `*.mp4`, `*.avi`, `*.mov`, `*.mkv`, `*.zip`, `*.tar`, `*.gz`.
   - Always run `git status` before staging files to verify no raw video frames, dataset archives, or large annotation dumps appear as untracked files.
