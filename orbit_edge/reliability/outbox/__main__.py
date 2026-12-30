"""Run a reproducible standalone CORE-08 evaluation."""

import json

from .fixtures import run_fixture_demo


def main() -> None:
    print(json.dumps(run_fixture_demo(), indent=2))


if __name__ == "__main__":
    main()
