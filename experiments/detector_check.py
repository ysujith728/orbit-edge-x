"""Compare the detector with COCO val2017 labels, which YOLO11n was not trained on.

Photographs are downloaded into the ignored ``runtime/`` folder. For your own phone clip use
``experiments.core02_field_check``, where a person labels 30 pictures first.
"""

import argparse
import json
import random
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from statistics import median
from urllib.request import urlopen

sys.path.insert(0, str(Path(__file__).parents[1]))

CONFIDENCE = 0.4  # The worker's default.
SAME = 0.5


def overlap(first, second) -> float:
    width = min(first[2], second[2]) - max(first[0], second[0])
    height = min(first[3], second[3]) - max(first[1], second[1])
    if width <= 0 or height <= 0:
        return 0.0
    shared = width * height
    return shared / (sum((b[2] - b[0]) * (b[3] - b[1]) for b in (first, second)) - shared)


def match(found: list[tuple], labelled: list[tuple], ignored: list[tuple] = ()) -> tuple[int, int, int]:
    """Return correct, extra and missed boxes. ``found`` is ordered by confidence."""
    left = list(labelled)
    correct = extra = 0
    for box in found:
        best = max(left, key=lambda item: overlap(box, item), default=None)
        if best is not None and overlap(box, best) >= SAME:
            left.remove(best)
            correct += 1
        elif not any(overlap(box, item) > 0.1 for item in ignored):
            extra += 1
    return correct, extra, len(left)


def summary(correct: int, extra: int, missed: int) -> dict:
    return {
        "correct": correct, "extra": extra, "missed": missed,
        "precision": round(correct / (correct + extra), 3) if correct + extra else None,
        "recall": round(correct / (correct + missed), 3) if correct + missed else None,
    }


def detector(model: str, confidence: float):
    from src.edge_ai.detector import YoloDetector

    return YoloDetector(model, confidence)


def boxes(engine, pixels) -> tuple[list[tuple], float]:
    from src.edge_ai.video_source import Frame

    started = time.perf_counter()
    found = engine.detect(Frame(pixels, "check", 1, 1))
    took = (time.perf_counter() - started) * 1000
    found.sort(key=lambda item: -item.confidence)
    return [(item.label, item.bbox_xyxy) for item in found], took


def photos(args) -> dict:
    import cv2

    data = json.loads(args.annotations.read_text(encoding="utf-8"))
    names = {item["id"]: item["name"] for item in data["categories"]}
    images = {item["id"]: item for item in data["images"]}
    labels: dict[int, list] = {}
    for item in data["annotations"]:
        labels.setdefault(item["image_id"], []).append(item)
    with_people = sorted(
        key for key, rows in labels.items()
        if any(names[r["category_id"]] == "person" and not r["iscrowd"] for r in rows)
    )
    chosen = random.Random(args.seed).sample(with_people, args.count)
    args.folder.mkdir(parents=True, exist_ok=True)

    def fetch(key: int) -> Path:
        path = args.folder / images[key]["file_name"]
        if not path.exists():
            with urlopen(f"http://images.cocodataset.org/val2017/{path.name}", timeout=30) as reply:
                path.write_bytes(reply.read())
        return path

    with ThreadPoolExecutor(8) as pool:
        files = dict(zip(chosen, pool.map(fetch, chosen), strict=True))
    engine = detector(args.model, args.confidence)
    totals = {"person, all sizes": [0, 0, 0], "person, at least a quarter of the height": [0, 0, 0]}
    times = []
    for key, path in files.items():
        pixels = cv2.imread(str(path))
        found, took = boxes(engine, pixels)
        times.append(took)
        people = [box for label, box in found if label == "person"]
        rows = [r for r in labels[key] if names[r["category_id"]] == "person"]
        edges = [(r["bbox"][0], r["bbox"][1], r["bbox"][0] + r["bbox"][2], r["bbox"][1] + r["bbox"][3])
                 for r in rows]
        crowd = [e for e, r in zip(edges, rows, strict=True) if r["iscrowd"]]
        single = [e for e, r in zip(edges, rows, strict=True) if not r["iscrowd"]]
        tall = pixels.shape[0] / 4
        big = [e for e in single if e[3] - e[1] >= tall]
        small = [e for e in single if e[3] - e[1] < tall]
        for name, wanted, skip, seen in (
            ("person, all sizes", single, crowd, people),
            ("person, at least a quarter of the height", big, crowd + small,
             [p for p in people if p[3] - p[1] >= tall]),
        ):
            for index, value in enumerate(match(seen, wanted, skip)):
                totals[name][index] += value
    return {
        "input": f"{args.count} COCO val2017 photographs with people, seed {args.seed}",
        "model": Path(args.model).name, "confidence": args.confidence, "same_box_overlap": SAME,
        **{name: summary(*values) for name, values in totals.items()},
        "detection_ms_median": round(median(times[1:])),
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--annotations", type=Path, required=True, help="instances_val2017.json")
    parser.add_argument("--model", default="yolo11n.pt")
    parser.add_argument("--confidence", type=float, default=CONFIDENCE)
    parser.add_argument("--seed", type=int, default=20270104)
    parser.add_argument("--count", type=int, default=150)
    parser.add_argument("--folder", type=Path, default=Path("runtime") / "detector-photos")
    print(json.dumps(photos(parser.parse_args()), indent=2))


if __name__ == "__main__":
    main()
