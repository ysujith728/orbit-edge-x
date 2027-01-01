"""CORE-02 field check: blind frame picks, hand labels, scoring and timed live runs.

Use one output folder per condition, outside the repository. Label before running
YOLO on the clip, so its boxes cannot influence the count.

    python -m experiments.core02_field_check pick --clip CLIP --condition normal --output DIR
    python -m experiments.core02_field_check label --output DIR
    python -m experiments.core02_field_check score --model yolo11n.pt --output DIR
    python -m experiments.core02_field_check live --camera URL --phone "MODEL" \
        --condition normal --model yolo11n.pt --output DIR
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import secrets
import signal
import subprocess
import sys
import time
from itertools import pairwise
from pathlib import Path
from threading import Thread

from experiments.core02_real_video import REPOSITORY, draw, summary

CONDITIONS = ("normal", "dim", "far")
MATCH_IOU = 0.5
Box = tuple[float, float, float, float]


def pick_indices(total: int, count: int, seed: int) -> list[int]:
    """Pick one random frame from each of ``count`` equal parts of the clip."""
    if count < 1 or total < count:
        raise ValueError(f"cannot pick {count} frames from {total}")
    rng = random.Random(seed)
    edges = [total * part // count for part in range(count + 1)]
    return [rng.randrange(low, high) for low, high in pairwise(edges)]


def iou(first: Box, second: Box) -> float:
    width = min(first[2], second[2]) - max(first[0], second[0])
    height = min(first[3], second[3]) - max(first[1], second[1])
    if width <= 0 or height <= 0:
        return 0.0
    shared = width * height
    areas = sum((box[2] - box[0]) * (box[3] - box[1]) for box in (first, second))
    return shared / (areas - shared)


def match(people: list[Box], found: list[tuple[float, Box]]) -> dict[str, int]:
    """Match one box to one person, most confident first. Extra boxes are false."""
    unmatched = list(people)
    hits = 0
    for _, box in sorted(found, key=lambda item: -item[0]):
        best = max(unmatched, key=lambda person: iou(person, box), default=None)
        if best is not None and iou(best, box) >= MATCH_IOU:
            unmatched.remove(best)
            hits += 1
    return {"found": hits, "missed": len(unmatched), "false": len(found) - hits}


def summarize_live(samples: list[dict], camera_id: str) -> dict[str, object]:
    """Summarize timestamped ``EdgeWorker.status()`` lines."""
    if len(samples) < 2:
        raise ValueError("a live summary needs at least two status samples")
    first, last = samples[0], samples[-1]
    runtime = last["at_s"] - first["at_s"]
    cameras = [sample["status"]["cameras"][camera_id] for sample in samples]
    received = cameras[-1]["frames_received"] - cameras[0]["frames_received"]
    rates = [camera["fps"] for camera in cameras if camera["fps"] is not None]
    latency = [
        sample["status"]["inference_ms"]
        for sample in samples
        if sample["status"]["inference_ms"] is not None
    ]
    analysed = (
        last["status"]["analysed"][camera_id] - first["status"]["analysed"][camera_id]
    )
    return {
        "runtime_s": round(runtime, 1),
        "status_samples": len(samples),
        "frames_received": received,
        "frames_analysed": analysed,
        "frames_skipped_for_newer": cameras[-1]["frames_skipped"]
        - cameras[0]["frames_skipped"],
        "camera_fps_overall": round(received / runtime, 2),
        "camera_fps_sampled": {
            **summary(rates),
            "min": round(min(rates), 2),
        }
        if rates
        else None,
        "analysed_fps": round(analysed / runtime, 2),
        "inference_ms_sampled": summary(latency) if latency else None,
        "reconnects": cameras[-1]["reconnects"],
        "samples_camera_not_live": sum(c["status"] != "live" for c in cameras),
        "samples_head_unreachable": sum(
            not sample["status"]["head_reachable"] for sample in samples
        ),
        "errors_seen": sorted(
            {
                f"{name}: {error}"
                for sample in samples
                for name, error in sample["status"]["errors"].items()
            }
        ),
        "events_dropped": last["status"]["events_dropped"],
        "worker_memory_mb_first_last": [
            round(first["memory_mb"]),
            round(last["memory_mb"]),
        ],
    }


def _save(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def pick(args: argparse.Namespace) -> None:
    import cv2

    if (args.output / "picks.json").exists():
        raise SystemExit(
            "This folder already has picks. Keep them, or use a new folder."
        )
    capture = cv2.VideoCapture(str(args.clip))
    total = 0
    while capture.grab():
        total += 1
    capture.release()
    chosen = set(pick_indices(total, args.count, args.seed))
    capture = cv2.VideoCapture(str(args.clip))
    fps = capture.get(cv2.CAP_PROP_FPS)
    for index in range(total):
        capture.grab()
        if index in chosen:
            ok, pixels = capture.retrieve()
            if not ok or not cv2.imwrite(
                str(args.output / f"frame-{index:06d}.png"), pixels
            ):
                raise SystemExit(f"could not save frame {index}")
    capture.release()
    _save(
        args.output / "picks.json",
        {
            "clip_sha256": hashlib.sha256(args.clip.read_bytes()).hexdigest(),
            "condition": args.condition,
            "clip_frames": total,
            "clip_seconds": round(total / fps, 1) if fps > 0 else None,
            "seed": args.seed,
            "frames": sorted(chosen),
        },
    )
    print(f"Saved {len(chosen)} pictures. Label them before running YOLO on this clip.")


def label(args: argparse.Namespace) -> None:
    import cv2

    picks = _load(args.output / "picks.json")
    path = args.output / "labels.json"
    labels = _load(path) if path.exists() else {}
    print("Drag a box around the visible part of each person, then press SPACE.")
    print("Press ESC when everyone in the picture has a box, or nobody is in it.")
    for number, index in enumerate(picks["frames"], 1):
        if str(index) in labels:
            continue
        pixels = cv2.imread(str(args.output / f"frame-{index:06d}.png"))
        height, width = pixels.shape[:2]
        scale = min(1.0, 1200 / width, 750 / height)
        shown = cv2.resize(pixels, None, fx=scale, fy=scale)
        title = f"Picture {number} of {len(picks['frames'])}"
        drawn = cv2.selectROIs(title, shown, showCrosshair=False)
        cv2.destroyAllWindows()
        labels[str(index)] = [
            [float(v / scale) for v in (x, y, x + w, y + h)]
            for x, y, w, h in drawn
            if w > 0 and h > 0
        ]
        _save(path, labels)
        print(f"{title}: {len(labels[str(index)])} people")


def score(args: argparse.Namespace) -> None:
    import cv2

    from src.edge_ai.detector import YoloDetector
    from src.edge_ai.inference import InferenceRunner
    from src.edge_ai.video_source import Frame

    picks = _load(args.output / "picks.json")
    labels = _load(args.output / "labels.json")
    missing = [index for index in picks["frames"] if str(index) not in labels]
    if missing:
        raise SystemExit(f"Label these pictures first: {missing}")
    runner = InferenceRunner(
        "core02-field", None, YoloDetector(str(args.model), args.confidence)
    )
    pictures = [
        Frame(
            cv2.imread(str(args.output / f"frame-{index:06d}.png")),
            picks["condition"],
            index + 1,
            time.time_ns() // 1_000_000,
        )
        for index in picks["frames"]
    ]
    runner.detector.detect(pictures[0])  # Warm up; not counted in the timing.
    name = f"{args.model.stem}-conf-{args.confidence}"
    annotated = args.output / f"annotated-{name}"
    annotated.mkdir(exist_ok=True)
    rows, latency = [], []
    for index, frame in zip(picks["frames"], pictures):
        event = runner.infer_frame(frame)
        latency.append(runner.last_inference_ms)
        found = [
            (item.confidence, item.bbox_xyxy)
            for item in event.detections
            if item.label == "person"
        ]
        people = [tuple(box) for box in labels[str(index)]]
        rows.append({"frame": index, "people": len(people), **match(people, found)})
        cv2.imwrite(str(annotated / f"frame-{index:06d}.jpg"), draw(frame, event))
    totals = {
        key: sum(row[key] for row in rows)
        for key in ("people", "found", "missed", "false")
    }
    boxes = totals["found"] + totals["false"]
    report = {
        "condition": picks["condition"],
        "model": args.model.name,
        "weights_sha256": hashlib.sha256(args.model.read_bytes()).hexdigest(),
        "confidence_threshold": args.confidence,
        "matching_rule": f"one box per person, highest confidence first, IoU >= {MATCH_IOU}",
        "pictures": len(rows),
        "totals": totals,
        "recall": round(totals["found"] / totals["people"], 4)
        if totals["people"]
        else None,
        "precision": round(totals["found"] / boxes, 4) if boxes else None,
        "inference_ms": summary(latency),
        "rows": rows,
    }
    _save(args.output / f"score-{name}.json", report)
    print(json.dumps({k: v for k, v in report.items() if k != "rows"}, indent=2))


def live(args: argparse.Namespace) -> None:
    """Run the project's own Head and worker commands and record the worker status."""
    import psutil

    from src.edge_ai.phone_stream import safe_url

    shown_url = safe_url(args.camera)
    environment = {
        **os.environ,
        "PYTHONUNBUFFERED": "1",
        "ORBIT_TESTBED_JOIN_TOKEN": secrets.token_hex(16),
        "ORBIT_TESTBED_NODE_TOKEN": secrets.token_hex(16),
    }
    stamp = time.strftime("%Y%m%d-%H%M%S")
    data = args.output / f"live-{args.condition}-{stamp}"
    data.mkdir()
    command = [sys.executable, "-m", "orbit_edge.live"]
    processes, samples = [], []
    with (
        (data / "head.log").open("w") as head_log,
        (data / "worker.log").open("w") as worker_log,
    ):
        try:
            processes.append(
                subprocess.Popen(
                    [*command, "head", "--topology", "examples/two-phones.json"]
                    + ["--data-dir", str(data)],
                    cwd=REPOSITORY,
                    env=environment,
                    stdout=head_log,
                    stderr=head_log,
                )
            )
            time.sleep(2)
            worker = subprocess.Popen(
                [*command, "worker", "--node", "laptop-a"]
                + ["--head", "http://127.0.0.1:8765"]
                + ["--camera", f"phone-1={args.camera}"]
                + ["--model", str(args.model.resolve())]
                + ["--confidence", str(args.confidence), "--data-dir", str(data)],
                cwd=REPOSITORY,
                env=environment,
                text=True,
                stdout=subprocess.PIPE,
                stderr=worker_log,
            )
            processes.append(worker)
            usage = psutil.Process(worker.pid)

            def collect() -> None:
                for line in worker.stdout:
                    worker_log.write(line)
                    if not line.startswith("{"):
                        continue
                    status = json.loads(line)
                    if samples or status["cameras"]["phone-1"]["status"] == "live":
                        try:
                            memory = usage.memory_info().rss / 1e6
                        except psutil.Error:
                            continue
                        samples.append(
                            {
                                "at_s": time.monotonic(),
                                "memory_mb": memory,
                                "status": status,
                            }
                        )

            reader = Thread(target=collect, daemon=True)
            reader.start()
            deadline = time.monotonic() + args.minutes * 60 + 60
            while time.monotonic() < deadline:
                if any(process.poll() is not None for process in processes):
                    print(f"A process stopped early. See {data}")
                    break
                if (
                    samples
                    and samples[-1]["at_s"] - samples[0]["at_s"] >= args.minutes * 60
                ):
                    break
                time.sleep(1)
        except KeyboardInterrupt:
            print("Stopped early by the user.")
        finally:
            for process in reversed(processes):
                if process.poll() is None:
                    process.send_signal(signal.SIGINT)
                    try:
                        process.wait(15)
                    except subprocess.TimeoutExpired:
                        process.kill()
            if len(processes) == 2:
                reader.join(5)
    if len(samples) < 2:
        raise SystemExit(f"The camera never went live. See {data}")
    result = summarize_live(samples, "phone-1")
    report = {
        "condition": args.condition,
        "phone": args.phone,
        "camera": shown_url,
        "model": args.model.name,
        "confidence_threshold": args.confidence,
        "requested_s": args.minutes * 60,
        "completed": result["runtime_s"] >= args.minutes * 60,
        **result,
    }
    (data / "samples.jsonl").write_text(
        "".join(json.dumps(sample) + "\n" for sample in samples), encoding="utf-8"
    )
    _save(data / "report.json", report)
    print(json.dumps(report, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    commands = parser.add_subparsers(dest="command", required=True)
    steps = {}
    for name, action in (
        ("pick", pick),
        ("label", label),
        ("score", score),
        ("live", live),
    ):
        steps[name] = commands.add_parser(name)
        steps[name].set_defaults(action=action)
        steps[name].add_argument("--output", type=Path, required=True)
    steps["pick"].add_argument("--clip", type=Path, required=True)
    steps["pick"].add_argument("--count", type=int, default=30)
    steps["pick"].add_argument("--seed", type=int, default=20270104)
    for name in ("pick", "live"):
        steps[name].add_argument("--condition", choices=CONDITIONS, required=True)
    for name in ("score", "live"):
        steps[name].add_argument("--model", type=Path, required=True)
        steps[name].add_argument("--confidence", type=float, default=0.4)
    steps["live"].add_argument("--camera", required=True, help="phone stream URL")
    steps["live"].add_argument("--phone", required=True, help="phone model")
    steps["live"].add_argument("--minutes", type=float, default=10)
    args = parser.parse_args()
    args.output = args.output.expanduser().resolve()
    if args.output.is_relative_to(REPOSITORY):
        parser.error("--output must be outside the repository: it receives footage")
    for name in ("clip", "model"):
        if hasattr(args, name):
            path = getattr(args, name).expanduser()
            if not path.is_file():
                parser.error(f"--{name} file does not exist: {path}")
            setattr(args, name, path)
    args.output.mkdir(parents=True, exist_ok=True)
    args.action(args)


if __name__ == "__main__":
    main()
