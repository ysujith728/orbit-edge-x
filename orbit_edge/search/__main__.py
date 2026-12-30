"""Ask three synthetic laptops, one of them offline: python -m orbit_edge.search."""

import json
import sys
from uuid import uuid4

from orbit_edge.handover.models import TrackEvent

from .federated import ask
from .index import SightingIndex
from .phrase import parse_phrase

NOW = 1_800_000_000_000


def main() -> None:
    text = " ".join(sys.argv[1:]) or "red backpack last 10 minutes"
    indexes = {}
    for node, label, colour, age in (
        ("laptop-a", "backpack", "red", 240_000),
        ("laptop-b", "backpack", "blue", 60_000),
    ):
        indexes[node] = SightingIndex()
        indexes[node].record(
            TrackEvent(
                event_id=uuid4(), node_id=node, camera_id=f"phone-{node[-1]}",
                timestamp_ms=NOW - age, local_track_id="1", label=label,
                bbox=(0.1, 0.1, 0.2, 0.3), synthetic=True,
            ),
            colour,
        )
    parsed = parse_phrase(text, NOW)
    nodes = {**{node: node for node in indexes}, "laptop-c": None}
    result = ask(parsed.query, nodes, lambda node, query: indexes[node].search(query))
    print(json.dumps(
        {"mode": "synthetic fixture", "question": text, "ignored_words": parsed.ignored,
         **result.model_dump(mode="json")}, indent=2,
    ))


if __name__ == "__main__":
    main()
