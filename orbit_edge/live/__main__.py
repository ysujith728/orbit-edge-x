"""Live edge slice.

    python -m orbit_edge.live demo
    python -m orbit_edge.live head --topology examples/two-phones.json --lan
    python -m orbit_edge.live rehearse
    python -m orbit_edge.live worker --node laptop-a --head http://HEAD-IP:8765 \\
        --host 0.0.0.0 --advertise MY-IP --camera phone-1=http://PHONE-IP:8080/video

Set ORBIT_TESTBED_JOIN_TOKEN on every laptop and a different
ORBIT_TESTBED_NODE_TOKEN (16+ characters) on each worker.
"""

import argparse
import json
import os
import time
from pathlib import Path
from urllib.request import ProxyHandler, build_opener, install_opener

from orbit_edge.pacing import PaceConfig


def _secret(name: str, parser: argparse.ArgumentParser) -> str:
    value = os.environ.get(name, "")
    if len(value) < 16:
        parser.error(f"set {name} to at least 16 characters")
    return value


def _cameras(values: list[str], parser: argparse.ArgumentParser) -> dict[str, str]:
    cameras = {}
    for value in values:
        camera_id, separator, target = value.partition("=")
        if not separator or not camera_id or not target or camera_id in cameras:
            parser.error("use --camera ID=URL, ID=webcam:0 or ID=clip.mp4, with unique IDs")
        cameras[camera_id] = target
    return cameras


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    commands = parser.add_subparsers(dest="command", required=True)
    demo = commands.add_parser("demo", help="whole story on one computer")
    demo.add_argument("--port", type=int, default=0)
    demo.add_argument("--hold", action="store_true", help="keep running for the dashboard")
    demo.add_argument("--open", action="store_true", help="keep running and open the dashboard")
    head = commands.add_parser("head", help="coordinator and dashboard API")
    head.add_argument("--topology", type=Path, required=True)
    head.add_argument("--port", type=int, default=8765)
    head.add_argument("--dashboard-origin", default="http://127.0.0.1:5173")
    head.add_argument("--dashboard-peer", action="append", default=[],
                      help="extra address allowed to read the dashboard API")
    head.add_argument("--data-dir", type=Path, default=Path("runtime"))
    head.add_argument("--lan", action="store_true", help="accept workers from the LAN")
    worker = commands.add_parser("worker", help="laptop that analyses cameras")
    worker.add_argument("--node", required=True)
    worker.add_argument("--head", required=True)
    worker.add_argument("--camera", action="append", required=True)
    worker.add_argument("--host", default="127.0.0.1")
    worker.add_argument("--advertise", help="address the Head uses to reach this laptop")
    worker.add_argument("--port", type=int, default=8766)
    worker.add_argument("--model", default="yolo11n.pt")
    worker.add_argument("--confidence", type=float, default=0.4)
    worker.add_argument("--max-fps", type=float, default=5)
    worker.add_argument("--idle-fps", type=float, default=2,
                        help="rate for a quiet camera; equal to --max-fps turns pacing off")
    worker.add_argument("--clip-minutes", type=float, default=10,
                        help="how long pictures stay in memory; 0 keeps none and turns video off")
    worker.add_argument("--pose-model", default="yolo11n-pose.pt",
                        help="model for Ghost View, used only while somebody watches; none turns it off")
    worker.add_argument("--data-dir", type=Path, default=Path("runtime"))
    fake = commands.add_parser("fake-phone", help="serve one JPEG as a camera stream")
    fake.add_argument("--image", type=Path, required=True)
    fake.add_argument("--port", type=int, default=8080)
    fake.add_argument("--fps", type=float, default=10)
    check = commands.add_parser("check", help="test this laptop before a real run")
    check.add_argument("--head", help="Head address, for a worker laptop")
    check.add_argument("--camera", action="append", default=[])
    check.add_argument("--port", type=int, default=8766)
    report = commands.add_parser("report", help="save the measured results of a run")
    report.add_argument("--head", default="http://127.0.0.1:8765")
    report.add_argument("--output", type=Path, default=Path("runtime"))
    rehearse = commands.add_parser("rehearse", help="run the acceptance checks on one computer")
    rehearse.add_argument("--outage", type=float, default=30, help="seconds without the Head")
    rehearse.add_argument("--output", type=Path, default=Path("runtime") / "rehearsal")
    field = commands.add_parser("field-check", help="guide the same checks with real phones")
    field.add_argument("--head", default="http://127.0.0.1:8765")
    field.add_argument("--output", type=Path, default=Path("runtime") / "field-check")
    args = parser.parse_args()
    # Everything here is on the local network, so a system web proxy must not get in between.
    install_opener(build_opener(ProxyHandler({})))

    if args.command in {"rehearse", "field-check"}:
        from . import acceptance

        if args.command == "rehearse":
            results = acceptance.rehearse(args.output, outage_s=args.outage)
        else:
            results = acceptance.field_check(args.head, args.output)
        passed = sum(result.outcome == "passed" for result in results)
        print(f"\n{passed} of {len(results)} passed. Saved {args.output / 'acceptance.md'}")
        raise SystemExit(0 if passed == len(results) else 1)

    if args.command == "check":
        from . import check as checks

        results = [
            checks.check_python(),
            checks.check_packages(
                ("aiohttp", "numpy", "psutil", "pydantic", "cv2", "ultralytics"),
                "python -m pip install -r requirements-dev.txt -r requirements-edge-ai.txt",
            ),
            checks.check_tokens(
                ("ORBIT_TESTBED_JOIN_TOKEN", "ORBIT_TESTBED_NODE_TOKEN")
            ),
            checks.check_port(args.port),
            checks.check_disk(),
        ]
        if args.head:
            results.append(checks.check_head(args.head))
        if args.camera and results[1].ok:
            from .sources import open_camera

            for name, target in _cameras(args.camera, parser).items():
                results.append(checks.check_camera(name, target, open_camera))
        address = checks.local_address()
        ready = checks.show(results)
        print(f"This laptop's address: {address or 'unknown'} (use it for --advertise)")
        print("Ready." if ready else "Not ready. Fix the lines marked FIX and run this again.")
        raise SystemExit(0 if ready else 1)

    if args.command == "report":
        from urllib.request import urlopen

        args.output.mkdir(parents=True, exist_ok=True)
        stamp = time.strftime("%Y%m%d-%H%M%S")
        for suffix, query in (("json", ""), ("md", "?format=markdown")):
            with urlopen(f"{args.head.rstrip('/')}/v1/report{query}", timeout=10) as reply:
                path = args.output / f"run-{stamp}.{suffix}"
                path.write_bytes(reply.read())
                print(f"Saved {path}")
        return

    if args.command == "demo":
        from .demo import run_demo

        result = run_demo(
            port=args.port, hold=args.hold or args.open, open_browser=args.open
        )
        if not (args.hold or args.open):
            print(json.dumps(result, indent=2))
        return

    if args.command == "fake-phone":
        from src.edge_ai.fake_phone import create_fake_phone

        picture = args.image.read_bytes()
        with create_fake_phone(lambda: picture, port=args.port, fps=args.fps) as server:
            print(f"Fake phone: http://127.0.0.1:{args.port}/video", flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass
        return

    join_token = _secret("ORBIT_TESTBED_JOIN_TOKEN", parser)
    if args.command == "head":
        from aiohttp import web

        from .head import build_head
        from .site import SiteFile

        topology, site = SiteFile.load(args.topology.read_text(encoding="utf-8"))
        _, app = build_head(
            topology, join_token, site=site,
            incident_path=args.data_dir / "incidents.sqlite",
            dashboard_origin=args.dashboard_origin,
            allow_lan_workers=args.lan,
            dashboard_peers=frozenset({"127.0.0.1", *args.dashboard_peer}),
        )
        web.run_app(app, host="0.0.0.0" if args.lan else "127.0.0.1", port=args.port,
                    shutdown_timeout=2)
        return

    if args.host == "0.0.0.0" and not args.advertise:
        parser.error("--advertise is required with --host 0.0.0.0")
    if not 0 <= args.clip_minutes <= 60:
        parser.error("--clip-minutes must be between 0 and 60")
    node_token = _secret("ORBIT_TESTBED_NODE_TOKEN", parser)
    targets = _cameras(args.camera, parser)
    import numpy as np

    from orbit_edge.clips import ClipStore
    from src.edge_ai.detector import YoloDetector
    from src.edge_ai.video_source import Frame

    from .sources import open_camera
    from .worker import EdgeWorker

    detector = YoloDetector(args.model, args.confidence)
    print("Warming up the detector...", flush=True)
    detector.detect(Frame(np.zeros((480, 640, 3), dtype="uint8"), "warm-up", 1, 1))
    pose = None
    if args.pose_model != "none" and args.clip_minutes:
        from orbit_edge.clips.ghost import YoloPose

        try:
            pose = YoloPose(args.pose_model)
        except Exception as error:  # noqa: BLE001 - Ghost View must never stop the cameras
            print(f"Ghost View is off: {type(error).__name__} while loading {args.pose_model}. "
                  "Connect to the internet once so it can download.", flush=True)
    edge = EdgeWorker(
        node_id=args.node, head_url=args.head, join_token=join_token, node_token=node_token,
        cameras={name: open_camera(name, target) for name, target in targets.items()},
        detector=detector, model=Path(args.model).stem, data_dir=args.data_dir,
        host=args.host, advertise=args.advertise, port=args.port,
        pose=pose,
        clips=ClipStore(keep_ms=round(args.clip_minutes * 60_000)) if args.clip_minutes else None,
        pace=PaceConfig(idle_fps=min(args.idle_fps, args.max_fps), active_fps=args.max_fps),
    )
    edge.start()
    try:
        while "head" not in edge.camera_errors:
            time.sleep(5)
            print(json.dumps(edge.status()), flush=True)
        raise SystemExit("The Head refused this laptop. Check ORBIT_TESTBED_JOIN_TOKEN.")
    except KeyboardInterrupt:
        pass
    finally:
        edge.stop()


if __name__ == "__main__":
    main()
