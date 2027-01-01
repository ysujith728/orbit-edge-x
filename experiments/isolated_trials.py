"""Trials between isolated computers on one real machine, using Docker.

Every "computer" is a container with its own network interface, so bytes are read from that
interface and cables can be cut. All of them still share one processor. These results do not
replace the run with two physical laptops.

    docker build -t orbit-edge-trial -f experiments/trial.Dockerfile experiments
    python experiments/isolated_trials.py traffic   --clip CLIP.avi --models FOLDER
    python experiments/isolated_trials.py faults    --clip CLIP.avi --models FOLDER
    python experiments/isolated_trials.py transport

``--models`` holds yolo11n.pt. Use a clip of people who agreed to it, or a public one.
"""

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

IMAGE, NETWORK, PREFIX = "orbit-edge-trial", "orbit-edge-trial", "orbit-trial-"
NANOMQ = "emqx/nanomq@sha256:ed5a9bb892f58e59aa4e47a9932fb7e056f5ae57ba201414c793b8c961587784"
TOKEN = "trial-join-token-only"  # Lives for one trial on a private Docker network.


def docker(*args: str, check: bool = True) -> str:
    done = subprocess.run(["docker", *args], capture_output=True, text=True, timeout=120)
    if check and done.returncode:
        raise RuntimeError(f"docker {args[0]} failed: {done.stderr.strip()[-400:]}")
    return done.stdout.strip()


class Computers:
    """Containers of one trial. Only containers with this script's prefix are removed."""

    def __init__(self, clip: Path | None = None, models: Path | None = None) -> None:
        self._mounts = ["-v", f"{ROOT.as_posix()}:/repo:ro"]
        if clip:
            self._mounts += ["-v", f"{clip.resolve().as_posix()}:/clip:ro"]
        if models:
            self._mounts += ["-v", f"{models.resolve().as_posix()}:/models:ro"]
        self._names: list[str] = []

    def __enter__(self) -> "Computers":
        docker("network", "create", NETWORK)
        return self

    def __exit__(self, *_error: object) -> None:
        for name in self._names:
            docker("rm", "-f", PREFIX + name, check=False)
        docker("network", "rm", NETWORK, check=False)

    def start(self, name: str, *command: str, image: str = IMAGE) -> None:
        self._names.append(name)
        setup = [] if image != IMAGE else [
            *self._mounts, "-e", f"ORBIT_TESTBED_JOIN_TOKEN={TOKEN}",
            "-e", f"ORBIT_TESTBED_NODE_TOKEN=trial-node-token-{name}",
        ]
        docker("run", "-d", "--name", PREFIX + name, "--network", NETWORK,
               "--network-alias", name, *setup, image, *command)

    def run(self, name: str, *command: str) -> None:
        docker("exec", "-d", PREFIX + name, *command)

    def ask(self, name: str, code: str) -> str:
        return docker("exec", PREFIX + name, "python", "-c", code)

    def head(self, path: str) -> dict:
        return json.loads(self.ask("a", "from urllib.request import urlopen;print(urlopen("
                                        f"'http://127.0.0.1:8765{path}',timeout=5).read().decode())"))

    def read(self, name: str, path: str) -> str:
        return docker("exec", PREFIX + name, "cat", path)

    def sent_bytes(self, name: str) -> int:
        return int(self.read(name, "/sys/class/net/eth0/statistics/tx_bytes"))

    def cpu_seconds(self, name: str) -> float:
        return int(self.read(name, "/sys/fs/cgroup/cpu.stat").split()[1]) / 1e6

    def status(self, name: str) -> dict:
        lines = docker("logs", "--tail", "40", PREFIX + name).splitlines()
        found = [line for line in lines if line.startswith("{")]
        return json.loads(found[-1]) if found else {}


def until(test, seconds: float, step: float = 0.5) -> float | None:
    began = time.monotonic()
    while time.monotonic() - began < seconds:
        try:
            if test():
                return time.monotonic() - began
        except (RuntimeError, ValueError, KeyError):
            pass  # Still starting, or cut off on purpose.
        time.sleep(step)
    return None


PHONE = ("python", "experiments/isolated_trials.py", "phone")
HEAD = ("python", "-m", "orbit_edge.live", "head", "--lan", "--topology",
        "examples/two-phones.json", "--data-dir", "/tmp/head")


def worker(name: str, head: str, camera: str, source: str) -> tuple[str, ...]:
    return ("python", "-m", "orbit_edge.live", "worker", "--node", f"laptop-{name}", "--head", head,
            "--host", "0.0.0.0", "--advertise", name, "--camera", f"{camera}={source}",
            "--model", "/models/yolo11n.pt", "--pose-model", "none", "--data-dir", "/tmp/worker",
            "--idle-fps", "5", "--max-fps", "5")


def traffic(args) -> dict:
    """B has the camera. Central: B sends video to A. Edge: B analyses and sends records."""
    def window(mode: str) -> dict:
        with Computers(args.clip, args.models) as room:
            room.start("a", "sleep", "infinity")
            room.start("b", "sleep", "infinity")
            room.run("b", *PHONE)
            room.run("a", *HEAD)
            if until(lambda: room.head("/v1/health"), 30) is None:
                raise RuntimeError("the Head did not start")
            if mode == "central":
                room.run("a", *worker("a", "http://127.0.0.1:8765", "phone-1", "http://b:8080/video"))
            else:
                room.run("b", *worker("b", "http://a:8765", "phone-1", "http://127.0.0.1:8080/video"))
            if until(lambda: room.head("/v1/report")["totals"]["records"] > 20, 90) is None:
                raise RuntimeError("no records arrived")
            time.sleep(args.warmup)

            def reading() -> dict:
                totals = room.head("/v1/report")["totals"]
                return {"at": time.monotonic(), "tx": room.sent_bytes("b"),
                        "cpu_a": room.cpu_seconds("a"), "cpu_b": room.cpu_seconds("b"),
                        "analysed": totals["pictures_analysed"], "records": totals["records"]}

            first = reading()
            time.sleep(args.seconds)
            last = reading()
            report = room.head("/v1/report")
            length = last["at"] - first["at"]
            change = {key: last[key] - first[key] for key in first}
            return {
                "mode": mode, "seconds": round(length, 1), "b_tx_start": first["tx"],
                "b_tx_end": last["tx"], "b_kb_per_s": round(change["tx"] / length / 1000, 2),
                "analysed": change["analysed"], "records": change["records"],
                "cpu_s_a": round(change["cpu_a"], 1), "cpu_s_b": round(change["cpu_b"], 1),
                "delay_ms": report["delay_ms"],
            }

    rows = []
    for pair in range(args.pairs):
        for mode in ("central", "edge") if pair % 2 == 0 else ("edge", "central"):
            rows.append({"pair": pair + 1, **window(mode)})
            print(json.dumps(rows[-1]), flush=True)
    summary = {}
    for mode in ("central", "edge"):
        mine = [row for row in rows if row["mode"] == mode]
        summary[mode] = {
            key: {"median": median(row[key] for row in mine), "min": min(row[key] for row in mine),
                  "max": max(row[key] for row in mine)}
            for key in ("b_kb_per_s", "analysed", "cpu_s_a", "cpu_s_b")
        }
    return {"trial": "traffic", "windows": rows, "summary": summary}


def faults(args) -> dict:
    """Phones, laptops and the Head are five separate computers."""
    seen: dict[str, object] = {}
    with Computers(args.clip, args.models) as room:
        room.start("p1", *PHONE)
        room.start("p2", *PHONE, "--offset", "35")
        room.start("a", *HEAD)
        if until(lambda: room.head("/v1/health"), 30) is None:
            raise RuntimeError("the Head did not start")
        for name, camera, phone in (("w1", "phone-1", "p1"), ("w2", "phone-2", "p2")):
            room.start(name, *worker(name, "http://a:8765", camera, f"http://{phone}:8080/video"))

        def links() -> dict[str, str]:
            return {item["id"]: item["status"] for item in room.head("/v1/snapshot")["links"]}

        def report() -> dict:
            return room.head("/v1/report")

        up = ("stream:phone-1", "stream:phone-2", "control:laptop-w1", "control:laptop-w2")
        seen["all_live_after_s"] = until(lambda: all(links().get(key) == "live" for key in up), 90)
        room.start("intruder", "sh", "-c", "ORBIT_TESTBED_JOIN_TOKEN=not-the-right-token-1 " + " ".join(
            worker("intruder", "http://a:8765", "phone-9", "http://p1:8080/video")))
        refused = until(lambda: docker("inspect", "-f", "{{.State.Running}}", PREFIX + "intruder") == "false", 60)
        nodes = [node["node_id"] for node in room.head("/v1/snapshot")["nodes"]]
        seen["wrong_token"] = {"stopped_by_itself": refused is not None, "joined": nodes}
        print(json.dumps(seen), flush=True)

        docker("network", "disconnect", NETWORK, PREFIX + "p2")
        before = report()["arrivals"]
        lost = until(lambda: links()["stream:phone-2"] != "live", 40, 0.2)
        still = links()["control:laptop-w2"]
        unsure = until(lambda: report()["arrivals"]["unverifiable"] > before["unverifiable"], 90)
        after = report()["arrivals"]
        docker("network", "connect", "--alias", "p2", NETWORK, PREFIX + "p2")
        back = until(lambda: links()["stream:phone-2"] == "live", 40, 0.2)
        seen["phone_2_cut_off"] = {
            "shown_after_s": lost, "its_laptop": still, "could_not_be_checked_after_s": unsure,
            "missing_alerts_while_off": after["missing"] - before["missing"], "live_again_after_s": back}
        print(json.dumps(seen["phone_2_cut_off"]), flush=True)

        start = report()["totals"]
        first = {name: room.status(name) for name in ("w1", "w2")}
        docker("network", "disconnect", NETWORK, PREFIX + "a")
        time.sleep(args.outage)
        during = {name: room.status(name) for name in ("w1", "w2")}
        docker("network", "connect", "--alias", "a", NETWORK, PREFIX + "a")
        drained = until(lambda: all(
            room.status(name)["head_reachable"] and room.status(name)["events_waiting"] < 5
            for name in ("w1", "w2")), 60)
        end, last = report()["totals"], {name: room.status(name) for name in ("w1", "w2")}
        seen["head_cut_off"] = {
            "seconds": args.outage,
            "analysed_meanwhile": {n: sum(during[n]["analysed"].values()) - sum(first[n]["analysed"].values())
                                   for n in first},
            "records_waiting": {n: during[n]["events_waiting"] for n in during},
            "drained_after_s": drained,
            "delivered_late": end["replayed"] - start["replayed"],
            "repeated": end["duplicates"] - start["duplicates"],
            "dropped": {n: last[n]["events_dropped"] for n in last},
            "refused": {n: last[n]["events_refused"] for n in last}}
        print(json.dumps(seen["head_cut_off"]), flush=True)

        docker("kill", PREFIX + "w2")
        gone = until(lambda: links()["control:laptop-w2"] == "down", 30, 0.2)
        docker("start", PREFIX + "w2")
        again = until(lambda: links()["control:laptop-w2"] == "live", 90, 0.2)
        seen["laptop_2_killed"] = {"shown_after_s": gone, "back_after_s": again}
        print(json.dumps(seen["laptop_2_killed"]), flush=True)
    return {"trial": "faults", **seen}


def transport(args) -> dict:
    """The receiver, the sender and the broker are three computers."""
    tool = ("python", "experiments/isolated_trials.py")
    with Computers() as room:
        room.start("mq", image=NANOMQ)
        time.sleep(3)
        room.start("receiver", *tool, "receive")
        time.sleep(4)
        room.start("sender", "sleep", "infinity")
        rows = []
        for trial in range(args.pairs):
            for kind in ("http", "nanomq") if trial % 2 == 0 else ("nanomq", "http"):
                sent = docker("exec", PREFIX + "sender", *tool, "send", kind, "--events", str(args.events))
                rows.append({"trial": trial + 1, **json.loads(sent.splitlines()[-1])})
                print(json.dumps(rows[-1]), flush=True)
        job = subprocess.Popen(["docker", "exec", PREFIX + "sender", *tool, "send", "nanomq",
                                "--events", "1500", "--every", "0.01"],
                               stdout=subprocess.PIPE, text=True)
        time.sleep(6)
        docker("restart", "-t", "0", PREFIX + "mq")
        cut = json.loads(job.communicate(timeout=120)[0].splitlines()[-1])
        print(json.dumps(cut), flush=True)
    return {"trial": "transport", "broker": NANOMQ, "windows": rows, "broker_restarted": cut}


# Parts that run inside the containers ---------------------------------------

def phone(args) -> None:
    """Send the clip in a loop, as a phone camera app sends Motion JPEG."""
    import cv2

    from src.edge_ai.fake_phone import create_fake_phone

    clip, pictures = cv2.VideoCapture("/clip"), []
    while (read := clip.read())[0]:
        pictures.append(cv2.imencode(".jpg", read[1], [cv2.IMWRITE_JPEG_QUALITY, 80])[1].tobytes())
    began = time.monotonic() - args.offset

    def now() -> bytes:
        return pictures[int((time.monotonic() - began) * args.fps) % len(pictures)]

    create_fake_phone(now, host="0.0.0.0", port=8080, fps=args.fps).serve_forever()


def receive(_args) -> None:
    from threading import Thread

    from orbit_edge.transport.http import PeerServerState, create_server
    from orbit_edge.transport.mqtt_client import connect

    state = PeerServerState(token=TOKEN, max_events=100_000)
    Thread(target=create_server("0.0.0.0", 9000, state).serve_forever, daemon=True).start()
    got: set[str] = set()
    client = connect("mq", 1883)
    client.on_connect = lambda c, *_: c.subscribe("orbit/v1/nodes/+/tracks", qos=1)
    client.on_message = lambda _c, _d, message: got.add(json.loads(message.payload)["event_id"])
    client.subscribe("orbit/v1/nodes/+/tracks", qos=1)
    counter = create_counter(lambda: {"http": state.stats()["unique_events"], "nanomq": len(got)})
    counter.serve_forever()


def create_counter(read):
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            self.send_response(200)
            self.end_headers()
            self.wfile.write(json.dumps(read()).encode())

        def log_message(self, format, *args) -> None:
            pass

    return ThreadingHTTPServer(("0.0.0.0", 9001), Handler)


def send(args) -> None:
    from urllib.request import urlopen
    from uuid import uuid4

    from orbit_edge.transport.fixtures import v1_detection_event_dict
    from orbit_edge.transport.http import HttpTransportClient
    from orbit_edge.transport.models import TransportError
    from orbit_edge.transport.mqtt_client import PahoPublisher, connect
    from orbit_edge.transport.nanomq import NanoMqMetadataAdapter

    def received() -> int:
        with urlopen("http://receiver:9001", timeout=5) as reply:
            return json.load(reply)[args.kind]

    if args.kind == "http":
        client = HttpTransportClient("http://receiver:9000", TOKEN)
        deliver = client.send_event
    else:
        adapter = NanoMqMetadataAdapter(PahoPublisher(connect("mq", 1883), ack_timeout_s=2))
        deliver = lambda event: adapter.publish_metadata(event, channel="tracks")  # noqa: E731
    template, times, retries, longest = v1_detection_event_dict(), [], 0, 0.0
    before, began = received(), time.perf_counter()
    for _ in range(args.events):
        event = {**template, "event_id": str(uuid4())}
        started = time.perf_counter()
        while True:
            try:
                deliver(event)
                break
            except TransportError:
                retries += 1
                time.sleep(0.1)
        took = time.perf_counter() - started
        times.append(took * 1000)
        longest = max(longest, took)
        time.sleep(args.every)
    total = time.perf_counter() - began
    time.sleep(2)
    times.sort()
    print(json.dumps({
        "kind": args.kind, "sent": args.events, "received": received() - before, "retries": retries,
        "ack_p50_ms": round(median(times), 2), "ack_p95_ms": round(times[int(0.95 * len(times)) - 1], 2),
        "longest_wait_s": round(longest, 2), "events_per_s": round(args.events / total, 1)}))


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    for name, run in (("traffic", traffic), ("faults", faults), ("transport", transport)):
        command = commands.add_parser(name)
        command.set_defaults(run=run)
        command.add_argument("--output", type=Path, default=Path("runtime") / "isolated")
        if name != "transport":
            command.add_argument("--clip", type=Path, required=True)
            command.add_argument("--models", type=Path, required=True)
        if name != "faults":
            command.add_argument("--pairs", type=int, default=3)
        if name == "traffic":
            command.add_argument("--seconds", type=float, default=60)
            command.add_argument("--warmup", type=float, default=10)
        if name == "faults":
            command.add_argument("--outage", type=float, default=30)
        if name == "transport":
            command.add_argument("--events", type=int, default=1_000)
    inside = commands.add_parser("phone", help=argparse.SUPPRESS)
    inside.set_defaults(run=phone)
    inside.add_argument("--fps", type=float, default=10)
    inside.add_argument("--offset", type=float, default=0)
    commands.add_parser("receive", help=argparse.SUPPRESS).set_defaults(run=receive)
    inside = commands.add_parser("send", help=argparse.SUPPRESS)
    inside.set_defaults(run=send)
    inside.add_argument("kind", choices=["http", "nanomq"])
    inside.add_argument("--events", type=int, default=1_000)
    inside.add_argument("--every", type=float, default=0)
    args = parser.parse_args()
    result = args.run(args)
    if result:
        args.output.mkdir(parents=True, exist_ok=True)
        path = args.output / f"{result['trial']}.json"
        path.write_text(json.dumps(result, indent=2), encoding="utf-8")
        print(f"Saved {path}")


if __name__ == "__main__":
    main()
