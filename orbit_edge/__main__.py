"""Command-line entry point for the Review 1 prototype."""

import argparse
import json
from threading import Thread

from .head import create_server
from .worker import request_json, run_worker


def demo(frames: int) -> dict:
    token = "loopback-demo"
    server = create_server("127.0.0.1", 0, token)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        url = f"http://127.0.0.1:{server.server_port}"
        result = run_worker(url, "fixture-worker", token, frames)
        snapshot = request_json(url, "/snapshot", token)
        return {"mode": "single-host HTTP; synthetic input",
                **result, "head_retained_events": snapshot["retained_event_count"]}
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    head = commands.add_parser("head")
    head.add_argument("--host", default="127.0.0.1")
    head.add_argument("--port", type=int, default=8765)
    head.add_argument("--token", required=True)
    worker = commands.add_parser("worker")
    worker.add_argument("--head", required=True)
    worker.add_argument("--node", required=True)
    worker.add_argument("--token", required=True)
    worker.add_argument("--frames", type=int, default=20)
    local = commands.add_parser("demo")
    local.add_argument("--frames", type=int, default=20)
    args = parser.parse_args()
    if args.command == "head":
        with create_server(args.host, args.port, args.token) as server:
            print(f"Review Head listening on {args.host}:{server.server_port}", flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                return
    elif args.command == "worker":
        print(json.dumps(run_worker(args.head, args.node, args.token, args.frames), indent=2))
    else:
        print(json.dumps(demo(args.frames), indent=2))


if __name__ == "__main__":
    main()

