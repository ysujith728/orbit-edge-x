"""Summarise a run from what the Head actually measured."""

import platform
from collections.abc import Iterable
from math import ceil
from statistics import median


def spread(values: Iterable[float | None]) -> dict | None:
    """Median and 95th percentile, or None when nothing was measured."""
    known = sorted(value for value in values if value is not None)
    if not known:
        return None
    return {
        "samples": len(known),
        "median": round(median(known), 1),
        "p95": round(known[ceil(0.95 * len(known)) - 1], 1),
    }


def machine() -> dict:
    return {"platform": platform.platform(), "python": platform.python_version()}


def _cell(value: dict | None, unit: str) -> str:
    return "not measured" if value is None else f"{value['median']} / {value['p95']} {unit}"


def _ratio(value: float | None) -> str:
    return "not enough reviews" if value is None else f"{value:.0%}"


def to_markdown(report: dict) -> str:
    totals, score = report["totals"], report["score"]
    synthetic = {
        True: "**Generated pictures. This is not evidence from real cameras.**",
        False: "Real camera input.",
        None: "No records arrived, so the input type is unknown.",
    }[report["synthetic"]]
    lines = [
        f"# Run report: {report['site']}",
        "",
        synthetic,
        "",
        f"Length: {report['duration_s']} s. Head: {report['head']['platform']}, "
        f"Python {report['head']['python']}.",
        "",
        "## Totals",
        "",
        "| Measurement | Value |",
        "|---|---|",
        f"| Records received | {totals['records']} |",
        f"| Duplicates ignored | {totals['duplicates']} |",
        f"| Records delivered late after an outage | {totals['replayed']} |",
        f"| Text received | {totals['text_bytes']} bytes |",
        f"| Video and ghost views opened, straight from laptops | {totals['video_bytes']} bytes |",
        f"| Pictures analysed on laptops | {totals['pictures_analysed']} |",
        f"| Picture to Head delay, median / p95 | {_cell(report['delay_ms'], 'ms')} |",
        f"| Camera woken before arrival, median / p95 | {_cell(report['wake_lead_ms'], 'ms')} |",
        "",
        "## Arrivals and alerts",
        "",
        "| Result | Count |",
        "|---|---|",
        *(f"| {name.replace('_', ' ').capitalize()} | {count} |"
          for name, count in report["arrivals"].items() if name != "pending"),
        f"| Alerts confirmed real | {score['real']} |",
        f"| False alarms | {score['false_alarm']} |",
        f"| Not reviewed | {score['unreviewed']} |",
        f"| Missed by the system | {score['missed']} |",
        f"| Precision | {_ratio(score['precision'])} |",
        f"| Recall | {_ratio(score['recall'])} |",
        "",
        "## Laptops, median / p95",
        "",
        "| Laptop | CPU | Detection | Head delay | Times offline |",
        "|---|---|---|---|---|",
        *(f"| {row['node_id']} | {_cell(row['cpu_pct'], '%')} | "
          f"{_cell(row['inference_ms'], 'ms')} | {_cell(row['rtt_ms'], 'ms')} | "
          f"{row['times_offline']} |" for row in report["nodes"]),
        "",
        "## Cameras",
        "",
        "| Camera | Input | Pictures analysed | Skipped | Reconnects |",
        "|---|---|---|---|---|",
        *(f"| {row['camera_id']} | {row['kind']} | "
          f"{'not measured' if row['analysed'] is None else row['analysed']} | "
          f"{row['frames_skipped']} | {row['reconnects']} |" for row in report["cameras"]),
        "",
    ]
    return "\n".join(lines)
