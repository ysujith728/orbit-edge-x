"""Run a reproducible synthetic CORE-05 evaluation."""

import json

from .fixtures import evaluate_fixture


def main():
    print(json.dumps(evaluate_fixture(), indent=2))


if __name__ == "__main__":
    main()
