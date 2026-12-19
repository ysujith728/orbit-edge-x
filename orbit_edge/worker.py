"""Synthetic edge workload and actual HTTP event delivery."""

import json
import time
from urllib.request import Request, urlopen

from .contracts import DetectionEvent, now_ms
from .frames import count_bright_pixels, synthetic_frame


def request_json(base_url: str, path: str, token: str,
                 payload: dict | None = None) -> dict:
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    request = Request(
        base_url.rstrip("/") + path,
        data=data,
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    )
    with urlopen(request, timeout=5) as response:
        return json.load(response)


def run_worker(head: str, node: str, token: str, frames: int) -> dict:
    if not 1 <= frames <= 1000:
        raise ValueError("frames must be between 1 and 1000")
    processing = []
    round_trips = []
    bytes_sent = 0
    for sequence in range(frames):
        captured = now_ms()
        frame = synthetic_frame(sequence)
        start = time.perf_counter()
        bright = count_bright_pixels(frame)
        processing.append((time.perf_counter() - start) * 1000)
        event = DetectionEvent.create(node, sequence, bright, captured).to_dict()
        bytes_sent += len(json.dumps(event).encode("utf-8"))
        start = time.perf_counter()
        request_json(head, "/events", token, event)
        round_trips.append((time.perf_counter() - start) * 1000)
    return {
        "source": "synthetic grayscale pixels; threshold baseline",
        "node": node,
        "frames": frames,
        "metadata_payload_bytes": bytes_sent,
        "raw_pixel_bytes": frames * len(frame),
        "mean_processing_ms": round(sum(processing) / frames, 3),
        "mean_http_round_trip_ms": round(sum(round_trips) / frames, 3),
    }

