"""Check the project's detector on pictures that people have labelled.

  photos  Compare with COCO val2017 labels, which YOLO11n was not trained on.
  sample  Take random pictures from your own clip and write a sheet for counting by hand.
  score   Compare the finished sheet with what the detector found.

Keep clips, pictures and sheets in the ignored ``runtime/`` folder. Never commit footage.
"""

import argparse
import csv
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


def sample(args) -> dict:
    import cv2

    args.folder.mkdir(parents=True, exist_ok=True)
    clip = cv2.VideoCapture(str(args.clip))
    length = int(clip.get(cv2.CAP_PROP_FRAME_COUNT))
    if length < args.count:
        raise SystemExit("the clip is too short or cannot be read")
    chosen = sorted(random.Random(args.seed).sample(range(length), args.count))
    engine, rows, times = detector(args.model, args.confidence), [], []
    for number in chosen:
        clip.set(cv2.CAP_PROP_POS_FRAMES, number)
        ok, pixels = clip.read()
        if not ok:
            continue
        cv2.imwrite(str(args.folder / f"{number:06d}.jpg"), pixels)
        found, took = boxes(engine, pixels)
        times.append(took)
        people = [box for label, box in found if label == "person"]
        for x1, y1, x2, y2 in people:
            cv2.rectangle(pixels, (int(x1), int(y1)), (int(x2), int(y2)), (80, 220, 90), 2)
        (args.folder / "detected").mkdir(exist_ok=True)
        cv2.imwrite(str(args.folder / "detected" / f"{number:06d}.jpg"), pixels)
        rows.append({"picture": f"{number:06d}.jpg", "people_by_hand": "", "wrong_boxes": "",
                     "people_by_yolo": len(people)})
    with (args.folder / "sheet.csv").open("w", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(output, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return {"pictures": len(rows), "sheet": str(args.folder / "sheet.csv"),
            "detection_ms_median": round(median(times[1:])),
            "next": "Fill people_by_hand from the plain pictures first. Then open detected/ and "
                    "fill wrong_boxes with the boxes that are not on a person. Run score."}


def score(args) -> dict:
    with args.sheet.open(newline="", encoding="utf-8-sig") as source:
        rows = list(csv.DictReader(source))
    correct = extra = missed = 0
    for row in rows:
        try:
            real, wrong, seen = (int(row[key]) for key in
                                 ("people_by_hand", "wrong_boxes", "people_by_yolo"))
        except ValueError as error:
            raise SystemExit(f"fill in every row first: {row['picture']}") from error
        if min(real, wrong, seen) < 0 or wrong > seen or seen - wrong > real:
            raise SystemExit(f"the counts do not fit together: {row['picture']}")
        correct, extra = correct + seen - wrong, extra + wrong
        missed += real - (seen - wrong)
    return {"pictures": len(rows), "people": summary(correct, extra, missed)}


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    for name, run in (("photos", photos), ("sample", sample), ("score", score)):
        command = commands.add_parser(name)
        command.set_defaults(run=run)
        if name == "score":
            command.add_argument("sheet", type=Path)
            continue
        command.add_argument("--model", default="yolo11n.pt")
        command.add_argument("--confidence", type=float, default=CONFIDENCE)
        command.add_argument("--seed", type=int, default=20270104)
        command.add_argument("--count", type=int, default=150 if name == "photos" else 30)
        command.add_argument("--folder", type=Path, default=Path("runtime") / f"detector-{name}")
        command.add_argument("--annotations" if name == "photos" else "--clip", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(args.run(args), indent=2))


if __name__ == "__main__":
    main()
