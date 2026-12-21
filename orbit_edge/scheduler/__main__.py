import argparse
from pathlib import Path

from orbit_edge.scheduler.fixtures import example
from orbit_edge.scheduler.models import Mode, PlacementRequest
from orbit_edge.scheduler.placement import MemoryReservations, place


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run standalone placement on a JSON request or fixture"
    )
    parser.add_argument("--input", type=Path)
    parser.add_argument("--mode", type=Mode, choices=list(Mode))
    args = parser.parse_args()
    request = (
        PlacementRequest.model_validate_json(args.input.read_bytes())
        if args.input
        else example()
    )
    if args.mode is not None:
        request = request.model_copy(update={"mode": args.mode})
    print(place(request, MemoryReservations()).model_dump_json(indent=2))


if __name__ == "__main__":
    main()
