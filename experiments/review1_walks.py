"""CORE-14 C14-T06. Prepare and score a paired walk trial without storing identities."""
import argparse
import csv
import json
import random
from pathlib import Path

FIELDS = ("walk", "condition", "edge", "timer")
OUTCOMES = {"arrived", "missing", "unverifiable", "silent"}


def plan(seed: int) -> list[dict[str, str]]:
    conditions = ["arrive"] * 10 + ["stop"] * 5 + ["blind"] * 5
    random.Random(seed).shuffle(conditions)
    return [dict(walk=str(i), condition=c, edge="", timer="")
            for i, c in enumerate(conditions, 1)]


def score(rows: list[dict[str, str]], seed: int) -> dict:
    expected = plan(seed)
    if len(rows) != len(expected):
        raise ValueError("Expected one block of 20 walks")
    for row, target in zip(rows, expected):
        if set(row) != set(FIELDS) or any(row[k] != target[k] for k in ("walk", "condition")):
            raise ValueError(f"Check columns, seed and walk order at walk {target['walk']}")
        for method in ("edge", "timer"):
            if row[method] not in OUTCOMES or (method == "timer" and row[method] == "unverifiable"):
                raise ValueError(f"Missing or invalid {method} outcome at walk {target['walk']}")

    def counts(method: str) -> dict:
        def count(condition: str, outcome: str) -> int:
            return sum(row["condition"] == condition and row[method] == outcome for row in rows)

        tp = count("stop", "missing")
        fp = count("arrive", "missing")
        return {
            "caught_of_5": tp,
            "missed_of_5": 5 - tp,
            "false_alerts_of_10": fp,
            "confirmed_arrivals_of_10": count("arrive", "arrived"),
            "precision_observable": tp / (tp + fp) if tp + fp else None,
            "recall_observable": tp / 5,
            "blind_alerts_of_5": count("blind", "missing"),
            "blind_abstentions_of_5": count("blind", "unverifiable"),
            "blind_silent_of_5": count("blind", "silent"),
            "blind_arrivals_of_5": count("blind", "arrived"),
            "silent_of_20": sum(row[method] == "silent" for row in rows),
        }

    return {"seed": seed, "walks": len(rows), "edge": counts("edge"), "timer": counts("timer")}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["plan", "score"])
    parser.add_argument("file", type=Path)
    parser.add_argument("--seed", type=int, default=20270104)
    parser.add_argument("--mode", choices=["rehearsal", "physical"], default="rehearsal")
    args = parser.parse_args()
    try:
        if args.action == "plan":
            args.file.parent.mkdir(parents=True, exist_ok=True)
            with args.file.open("x", newline="", encoding="utf-8") as output:
                writer = csv.DictWriter(output, fieldnames=FIELDS)
                writer.writeheader()
                writer.writerows(plan(args.seed))
        else:
            with args.file.open(newline="", encoding="utf-8-sig") as source:
                report = score(list(csv.DictReader(source)), args.seed)
            print(json.dumps({"operator_declared_mode": args.mode, **report}, indent=2))
    except (OSError, ValueError, csv.Error) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
