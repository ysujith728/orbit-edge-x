"""Check a laptop before the real run and say how to fix what is wrong."""

import importlib.util
import json
import os
import shutil
import socket
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass
from urllib.request import urlopen


@dataclass(frozen=True)
class Check:
    name: str
    ok: bool
    detail: str
    fix: str = ""


def check_python(version: tuple[int, ...] = tuple(sys.version_info[:3])) -> Check:
    text = ".".join(map(str, version[:3]))
    return Check("Python", version >= (3, 11), text, "Install Python 3.11 or newer.")


def check_packages(names: tuple[str, ...], fix: str, *, find=importlib.util.find_spec) -> Check:
    missing = [name for name in names if find(name) is None]
    return Check(
        "Packages", not missing, f"missing: {', '.join(missing)}" if missing else "installed", fix
    )


def check_tokens(names: tuple[str, ...], environment=os.environ) -> Check:
    bad = [name for name in names if len(environment.get(name, "")) < 16]
    return Check(
        "Secret tokens", not bad, f"not set: {', '.join(bad)}" if bad else "set",
        "Set each one to at least 16 characters in this terminal.",
    )


def check_port(port: int) -> Check:
    with socket.socket() as probe:
        try:
            if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
                probe.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            probe.bind(("0.0.0.0", port))
        except OSError:
            return Check(f"Port {port}", False, "already in use",
                         "Close the other program or choose another --port.")
    return Check(f"Port {port}", True, "free")


def check_disk(path: str = ".", minimum: int = 500_000_000) -> Check:
    free = shutil.disk_usage(path).free
    return Check("Disk space", free >= minimum, f"{free / 1e9:.1f} GB free",
                 "Free at least 0.5 GB for records.")


def check_head(url: str) -> Check:
    try:
        start = time.perf_counter()
        with urlopen(url.rstrip("/") + "/v1/health", timeout=4) as response:
            head_ms = json.load(response)["head_time_ms"]
        elapsed = (time.perf_counter() - start) * 1000
    except (OSError, ValueError, KeyError) as error:
        return Check("Head", False, f"no answer from {url} ({type(error).__name__})",
                     "Start the Head with --lan, check the address, and allow Python "
                     "through the firewall on private networks.")
    skew = abs(time.time() * 1000 - head_ms)
    return Check("Head", True, f"answered in {elapsed:.0f} ms, clocks differ by {skew:.0f} ms")


def check_camera(camera_id: str, target: str, open_camera: Callable, *,
                 watch_s: float = 4, start_s: float = 8) -> Check:
    fix = "Open the address in a browser, keep the phone awake, and use the same Wi-Fi."
    try:
        source, _ = open_camera(camera_id, target)
    except (OSError, ValueError, RuntimeError) as error:
        return Check(f"Camera {camera_id}", False, str(error), fix)
    try:
        frame = source.read(start_s)
        if frame is None:
            return Check(f"Camera {camera_id}", False, "no picture received", fix)
        time.sleep(watch_s)
        stats = source.stats()
        fps = "unknown" if stats.fps is None else f"{stats.fps:.0f}"
        return Check(f"Camera {camera_id}", stats.reconnects == 0,
                     f"{frame.width}x{frame.height}, {fps} FPS, {stats.reconnects} reconnects", fix)
    finally:
        source.close()


def local_address() -> str | None:
    """The address other laptops should use. No packet is sent."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        try:
            probe.connect(("192.168.255.255", 9))
            return probe.getsockname()[0]
        except OSError:
            return None


def show(checks: list[Check], say: Callable[[str], None] = print) -> bool:
    for item in checks:
        say(f"[{'OK' if item.ok else 'FIX'}] {item.name}: {item.detail}")
        if not item.ok and item.fix:
            say(f"      {item.fix}")
    return all(item.ok for item in checks)
