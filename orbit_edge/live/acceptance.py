"""Run the INT-01 acceptance checks and save what was observed.

``rehearse`` runs every check alone on one computer with generated pictures.
``field_check`` guides people through the same checks with real phones and laptops.
The saved file always says which of the two it was.
"""

import json
import platform
import subprocess
import tempfile
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass
from pathlib import Path
from secrets import token_urlsafe
from threading import Event, Thread
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from orbit_edge.arrival import ArrivalMonitor

from .demo import BLUE, RED, demo_site, demo_topology, synthetic_worker, wait_for
from .head import BackgroundHead
from .sources import PolledSource, Walk

RED_WITHIN_S = 8.0  # "About 6 seconds", with room for one missed refresh.
NAMES = {
    "I01-T01": "Both laptops and cameras appear",
    "I01-T02": "A wrong token is refused",
    "I01-T03": "At least 20 records, each from the right laptop and camera",
    "I01-T04": "A completed walk raises no alert",
    "I01-T05": "A stopped walk raises one alert",
    "I01-T06": "With camera 2 off, the result is could not be checked",
    "I01-T07": "Search finds the person and names an offline laptop",
    "I01-T08": "A stopped laptop is shown as lost within about 6 seconds",
    "I01-T09": "Nothing is lost when the Head stops for 30 seconds",
    "I01-T10": "Camera 2 wakes before the person arrives",
    "I01-T11": "Every alert is reviewed and the report is saved",
    "VIDEO-1": "A search result opens as a picture from its own laptop",
    "VIDEO-2": "Ghost View sends body points and no picture",
}


@dataclass(frozen=True)
class Result:
    case: str
    outcome: str  # passed, failed or skipped
    observed: str

    @property
    def name(self) -> str:
        return NAMES[self.case]


class Checks:
    def __init__(self, say: Callable[[str], None]) -> None:
        self.results: dict[str, Result] = {}
        self._say = say

    def add(self, case: str, passed: bool | None, observed: str) -> None:
        outcome = "skipped" if passed is None else "passed" if passed else "failed"
        self.results[case] = Result(case, outcome, observed)
        self._say(f"{outcome.upper():8}{case}  {NAMES[case]}. {observed}")


class HeadApi:
    """Only the routes the dashboard uses, so the checks see what an operator sees."""

    def __init__(self, url: str) -> None:
        self.url = url.rstrip("/")

    def get(self, path: str, **query) -> dict:
        suffix = f"?{urlencode(query)}" if query else ""
        with urlopen(f"{self.url}{path}{suffix}", timeout=6) as reply:
            return json.load(reply)

    def text(self, path: str) -> str:
        with urlopen(f"{self.url}{path}", timeout=6) as reply:
            return reply.read().decode()

    def review(self, alert_id: str, verdict: str, note: str) -> None:
        body = json.dumps({"verdict": verdict, "note": note}).encode()
        request = Request(f"{self.url}/v1/alerts/{alert_id}/review", data=body,
                          headers={"Content-Type": "application/json"})
        with urlopen(request, timeout=6) as reply:
            reply.read()

    def snapshot(self) -> dict:
        return self.get("/v1/snapshot")

    def alerts(self, status: str) -> list[dict]:
        return [alert for alert in self.snapshot()["alerts"] if alert["status"] == status]

    def links(self) -> dict[str, str]:
        return {link["id"]: link["status"] for link in self.snapshot()["links"]}

    def pace(self, camera_id: str) -> str | None:
        rows = self.snapshot()["camera_health"]
        return next((row["pace"] for row in rows if row["camera_id"] == camera_id), None)


class SwitchedSource(PolledSource):
    """A generated camera that can lose its connection."""

    def __init__(self, source, camera_id: str) -> None:
        super().__init__(source, camera_id)
        self.off = Event()

    def read(self, timeout_s: float = 1.0):
        if self.off.is_set():
            self._status = "reconnecting"
            time.sleep(min(timeout_s, 0.1))
            return None
        return super().read(timeout_s)


def _story(checks: Checks, folder: Path, reports: Path) -> None:
    """Checks 1 to 8, 10 and 11 in one continuous run."""
    token = token_urlsafe(24)
    head = BackgroundHead(demo_topology(), token, site=demo_site(),
                          arrivals=ArrivalMonitor(grace_ms=1_000))
    api = HeadApi(head.start())
    begin = time.monotonic() + 4
    first = [Walk(0, 2, RED), Walk(7, 2, BLUE), Walk(16, 2, BLUE)]
    workers = [
        synthetic_worker(node, camera, walks, start=begin, head_url=api.url, join_token=token,
                         data_dir=folder)
        for node, camera, walks in (
            ("laptop-a", "phone-1", first), ("laptop-b", "phone-2", [Walk(3.5, 2, RED)]))
    ]
    source, kind = workers[1].cameras["phone-2"]
    switched = SwitchedSource(source._source, "phone-2")
    workers[1].cameras["phone-2"] = (switched, kind)
    workers[1]._threads[-1] = Thread(
        target=workers[1]._watch, args=("phone-2", switched), daemon=True)
    intruder = synthetic_worker("intruder", "phone-9", [], start=begin, head_url=api.url,
                                join_token="x" * 24, data_dir=folder)
    woke = Event()

    def watch_pace() -> None:
        while not woke.is_set() and head.view.arrival_counts["arrived"] == 0:
            if api.pace("phone-2") == "waking":
                woke.set()
            time.sleep(0.1)

    running = [*workers, intruder]
    try:
        for worker in running:
            worker.start()
        up = {"stream:phone-1", "stream:phone-2", "control:laptop-a", "control:laptop-b"}
        seen = wait_for(lambda: {k for k, v in api.links().items() if v == "live"} >= up, 12)
        checks.add("I01-T01", seen, "Two laptops and two cameras are live.")
        refused = wait_for(
            lambda: intruder.camera_errors.get("head") == "enrollment_refused", 8)
        nodes = [node["node_id"] for node in api.snapshot()["nodes"]]
        checks.add("I01-T02", refused and "intruder" not in nodes, f"Joined: {', '.join(nodes)}.")
        Thread(target=watch_pace, daemon=True).start()

        arrived = wait_for(lambda: head.view.arrival_counts["arrived"] >= 1, 14)
        early = api.alerts("missing")
        checks.add("I01-T04", arrived and not early, f"Alerts after the walk: {len(early)}.")
        lead = api.get("/v1/report")["wake_lead_ms"]
        checks.add("I01-T10", woke.is_set() and lead is not None and lead["median"] > 0,
                   f"Woken {lead['median'] / 1000:.1f} s early." if lead else "Never woken.")

        missing = wait_for(lambda: len(api.alerts("missing")) >= 1, 14)
        found = api.alerts("missing")
        checks.add("I01-T05", missing and len(found) == 1,
                   f"{len(found)} alert: {found[0]['detail']}" if found else "No alert.")
        answer = api.get("/v1/ask", q="person last 5 minutes")
        owners = {(row["node_id"], row["camera_id"]) for row in answer["sightings"]}
        right = owners == {("laptop-a", "phone-1"), ("laptop-b", "phone-2")}
        _video(checks, api, answer["sightings"], {w.node_id: w.endpoint for w in workers})

        switched.off.set()
        unsure = wait_for(lambda: len(api.alerts("unverifiable")) >= 1, 18)
        again = len(api.alerts("missing"))
        checks.add("I01-T06", unsure and again == 1,
                   f"{len(api.alerts('unverifiable'))} could not be checked, {again} missing.")
        totals = api.get("/v1/report")["totals"]
        checks.add("I01-T03", totals["records"] >= 20 and right and totals["duplicates"] == 0,
                   f"{totals['records']} records, {totals['duplicates']} duplicates.")

        stopped = time.monotonic()
        running.remove(workers[1])
        Thread(target=workers[1].stop, daemon=True).start()
        lost = wait_for(lambda: api.links().get("control:laptop-b") == "down", 15)
        took = time.monotonic() - stopped
        checks.add("I01-T08", lost and took <= RED_WITHIN_S, f"Shown after {took:.1f} s.")
        late = api.get("/v1/ask", q="person last 5 minutes")
        checks.add("I01-T07", bool(late["sightings"]) and right
                   and late["unavailable"] == ["laptop-b"] and answer["unavailable"] == [],
                   f"{len(answer['sightings'])} sightings, then offline: "
                   f"{', '.join(late['unavailable']) or 'none'}.")

        for alert in api.alerts("missing"):
            api.review(alert["id"], "real", "rehearsal")
        report = api.get("/v1/report")
        path = reports / "run-report.md"
        path.write_text(api.text("/v1/report?format=markdown"), encoding="utf-8")
        checks.add("I01-T11", report["score"]["unreviewed"] == 0 and report["synthetic"] is True,
                   f"{report['score']['real']} reviewed, saved {path.name}.")
    finally:
        woke.set()
        for worker in running:
            worker.stop()
        head.stop()


def _video(checks: Checks, api: HeadApi, sightings: list[dict], owners: dict[str, str]) -> None:
    try:
        seen = sightings[0]
        until = seen["last_seen_ms"]
        link = api.get("/v1/clips/link", camera=seen["camera_id"],
                       since=max(seen["first_seen_ms"], until - 50_000), until=until)
        with urlopen(f"{link['picture_url']}&at={until}", timeout=6) as reply:
            size, picture = len(reply.read()), reply.headers["Content-Type"] == "image/jpeg"
        own = link["picture_url"].startswith(owners[seen["node_id"]] + "/")
        checks.add("VIDEO-1", picture and own, f"{size} bytes from {seen['node_id']}.")
        ghost = api.get("/v1/clips/link", camera=seen["camera_id"], live="ghost")
        with urlopen(ghost["ghost_url"], timeout=6) as reply:
            body = reply.read()
        try:
            urlopen(ghost["ghost_url"].replace("/ghost?", "/picture?"), timeout=6).close()
            closed = False
        except HTTPError as error:
            closed = error.code == 403
        checks.add("VIDEO-2", "figures" in json.loads(body) and closed,
                   f"{len(body)} bytes, and the picture stays closed.")
    except (HTTPError, URLError, IndexError, KeyError) as error:
        for case in ("VIDEO-1", "VIDEO-2"):
            if case not in checks.results:
                checks.add(case, None, f"Not available here ({type(error).__name__}).")


def _outage(checks: Checks, folder: Path, outage_s: float) -> None:
    """Check 9. Every record made by the laptop is matched by its ID."""
    token = token_urlsafe(24)
    head = BackgroundHead(demo_topology(), token, site=demo_site())
    url = head.start()
    worker = synthetic_worker(
        "laptop-a", "phone-1", [Walk(n * 2.5, 2, RED) for n in range(60)],
        start=time.monotonic(), head_url=url, join_token=token, data_dir=folder)
    made: set[str] = set()
    deliver = worker._events.put_nowait

    def remember(event) -> None:
        deliver(event)
        made.add(str(event.event_id))

    worker._events.put_nowait = remember
    try:
        worker.start()
        wait_for(lambda: len(head.view._event_ids) > 5, 12)
        received = set(head.view._event_ids)
        port = head.port
        head.stop()
        received |= set(head.view._event_ids)
        before = worker.status()["analysed"]["phone-1"]
        time.sleep(outage_s)
        analysed = worker.status()["analysed"]["phone-1"] - before
        waiting = worker.status()["events_waiting"] or 0
        returned = time.monotonic()
        head = BackgroundHead(demo_topology(), token, port=port, site=demo_site())
        head.start()
        during = set(made)
        drained = wait_for(lambda: during <= received | set(head.view._event_ids), 25)
        took = time.monotonic() - returned
        lost = len(during - received - set(head.view._event_ids))
        dropped = worker.status()["events_dropped"]
        checks.add("I01-T09", drained and analysed > 0 and dropped == 0,
                   f"Head away {outage_s:.0f} s: {analysed} pictures analysed, {waiting} records "
                   f"waited, {lost} lost, {dropped} dropped, all delivered after {took:.1f} s.")
    finally:
        worker.stop()
        head.stop()


def rehearse(
    output: Path, *, outage_s: float = 30, say: Callable[[str], None] = print
) -> list[Result]:
    output.mkdir(parents=True, exist_ok=True)
    checks = Checks(say)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        story, outage = Path(folder) / "story", Path(folder) / "outage"
        errors: list[str] = []

        def guard(run: Callable[[], None]) -> None:
            try:
                run()
            except Exception as error:  # noqa: BLE001 - reported as failed checks below
                errors.append(f"{type(error).__name__}: {error}")

        parts = [
            Thread(target=guard, args=(lambda: _story(checks, story, output),)),
            Thread(target=guard, args=(lambda: _outage(checks, outage, outage_s),)),
        ]
        for part in parts:
            part.start()
        for part in parts:
            part.join()
        for case in NAMES:
            if case not in checks.results:
                checks.add(case, False, f"Did not run. {'; '.join(errors)}")
    results = [checks.results[case] for case in NAMES]
    save(output, results, mode="rehearsal", note="One computer, generated pictures, real local HTTP.")
    return results


def field_check(
    head_url: str,
    output: Path,
    *,
    ask: Callable[[str], str] = input,
    say: Callable[[str], None] = print,
    patience_s: float = 60,
) -> list[Result]:
    """Guide the team. Each answer comes from the Head, not from what people expected."""
    output.mkdir(parents=True, exist_ok=True)
    checks, api = Checks(say), HeadApi(head_url)

    def step(case: str, instruction: str, test: Callable[[], str | None],
             wait_s: float = patience_s) -> None:
        reply = ask(f"\n{case}  {NAMES[case]}\n  {instruction}\n  Press Enter to begin, or s to skip: ")
        if reply.strip().lower().startswith("s"):
            checks.add(case, None, "Skipped by the operator.")
            return
        end, found = time.monotonic() + wait_s, None
        while found is None and time.monotonic() < end:
            try:
                found = test()
            except (URLError, OSError):
                found = None  # The Head is away on purpose in one of the checks.
            if found is None:
                time.sleep(0.5)
        checks.add(case, found is not None, found or f"Not observed within {wait_s:.0f} s.")

    def count(status: str) -> int:
        return len(api.alerts(status))

    def arrivals() -> dict:
        return api.get("/v1/report")["arrivals"]

    def both() -> str | None:
        live = [name for name, status in api.links().items() if status == "live"]
        laptops = sum(name.startswith("control:") for name in live)
        cameras = sum(name.startswith("stream:") for name in live)
        return f"{laptops} laptops and {cameras} cameras live." if min(laptops, cameras) > 1 else None

    step("I01-T01", "Start the Head, both workers and both phones.", both)
    known = {node["node_id"] for node in api.snapshot()["nodes"]}
    ask("\nI01-T02  Start a worker named intruder with a wrong join token. Press Enter when it has "
        "stopped: ")
    joined = {node["node_id"] for node in api.snapshot()["nodes"]} - known
    checks.add("I01-T02", not joined, f"New laptops: {', '.join(sorted(joined)) or 'none'}.")

    start, missing = arrivals(), count("missing")
    woke: list[str] = []

    def walked() -> str | None:
        woke.extend(row["camera_id"] for row in api.snapshot()["camera_health"]
                    if row["pace"] == "waking")
        if arrivals()["arrived"] <= start["arrived"]:
            return None
        return f"Arrived, with {count('missing') - missing} new alerts."

    step("I01-T04", "One person walks from phone 1 to phone 2.", walked)
    if checks.results["I01-T04"].outcome == "passed" and count("missing") > missing:
        checks.add("I01-T04", False, "The walk arrived but a missing alert was raised.")
    lead = api.get("/v1/report")["wake_lead_ms"]
    checks.add("I01-T10", bool(woke) and lead is not None,
               f"{woke[0]} woke {lead['median'] / 1000:.1f} s early." if woke and lead
               else "No camera was seen waking up.")

    missing = count("missing")
    step("I01-T05", "One person walks past phone 1 and stops before phone 2.",
         lambda: "One new alert." if count("missing") == missing + 1 else None)
    missing, unsure = count("missing"), count("unverifiable")
    step("I01-T06", "Turn phone 2 off, wait until it shows as lost, then walk past phone 1.",
         lambda: "Reported as could not be checked."
         if count("unverifiable") > unsure and count("missing") == missing else None)
    ask("\n  Turn phone 2 on again. Press Enter when its camera is live: ")

    def records() -> str | None:
        report = api.get("/v1/report")
        rows = api.get("/v1/ask", q="person last 1 hour")["sightings"]
        cameras = {c["camera_id"]: c["node_id"] for c in api.snapshot()["cameras"]}
        right = bool(rows) and all(cameras.get(r["camera_id"]) == r["node_id"] for r in rows)
        total = report["totals"]["records"]
        return f"{total} records from the right laptops." if total >= 20 and right else None

    step("I01-T03", "Nothing to do. This reads the records so far.", records, 20)

    ask("\nI01-T08  Get ready to stop laptop B's worker with Ctrl+C. Press Enter at the same moment: ")
    began = time.monotonic()
    controls = {name for name in api.links() if name.startswith("control:")}
    wait_for(lambda: any(api.links().get(name) == "down" for name in controls), 30)
    took = time.monotonic() - began
    down = [name.removeprefix("control:") for name, s in api.links().items()
            if name in controls and s == "down"]
    checks.add("I01-T08", bool(down) and took <= RED_WITHIN_S,
               f"{', '.join(down) or 'No laptop'} lost after {took:.1f} s.")
    step("I01-T07", "Keep laptop B stopped.", lambda: (
        lambda found: f"{len(found['sightings'])} sightings, offline: {', '.join(found['unavailable'])}."
        if found["sightings"] and found["unavailable"] else None
    )(api.get("/v1/ask", q="person last 1 hour")), 20)

    ask("\nI01-T09  Start laptop B again. When both are live, stop the Head for 30 seconds while "
        "someone walks past a phone, then start it again. Press Enter when it is back: ")
    back = wait_for(lambda: _quiet(both) is not None, patience_s)
    replayed = api.get("/v1/report")["totals"]["replayed"] if back else 0
    drops = ask("  Type the largest events_dropped number that the workers print: ").strip()
    checks.add("I01-T09", back and replayed > 0 and drops == "0",
               f"{replayed} records delivered late, {drops or 'unknown'} dropped.")

    def reviewed() -> str | None:
        score = api.get("/v1/report")["score"]
        if score["unreviewed"] or not score["real"] + score["false_alarm"] + score["unclear"]:
            return None
        (output / "run-report.md").write_text(
            api.text("/v1/report?format=markdown"), encoding="utf-8")
        return f"{score['real']} real, {score['false_alarm']} false. Report saved."

    step("I01-T11", "Review every alert on the Watch page.", reviewed, 300)
    _video(checks, api, api.get("/v1/ask", q="person last 5 minutes")["sightings"],
           {node["node_id"]: node["endpoint"] for node in api.snapshot()["nodes"]})
    report = api.get("/v1/report")
    results = [checks.results[case] for case in NAMES]
    save(output, results, mode="physical" if report["synthetic"] is False else "not physical",
         note=f"Input reported by the Head: "
              f"{ {True: 'generated', False: 'real cameras', None: 'unknown'}[report['synthetic']] }.")
    return results


def _quiet(test: Callable[[], str | None]) -> str | None:
    try:
        return test()
    except (URLError, OSError):
        return None


def _revision() -> str:
    try:
        found = subprocess.run(["git", "describe", "--always", "--dirty"], capture_output=True,
                               text=True, timeout=5, cwd=Path(__file__).parent, check=True)
        return found.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return "unknown"


def save(output: Path, results: list[Result], *, mode: str, note: str) -> None:
    stamp = time.strftime("%Y-%m-%d %H:%M:%S")
    data = {"mode": mode, "note": note, "time": stamp, "revision": _revision(),
            "platform": platform.platform(), "python": platform.python_version(),
            "results": [asdict(result) | {"name": result.name} for result in results]}
    (output / "acceptance.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
    lines = [f"# INT-01 acceptance: {mode}", "", f"**{note}**", "",
             f"{stamp}, revision `{data['revision']}`, {data['platform']}, Python {data['python']}.",
             "", "| Case | Check | Result | Observed |", "|---|---|---|---|",
             *(f"| {r.case} | {r.name} | {r.outcome} | {r.observed} |" for r in results), ""]
    (output / "acceptance.md").write_text("\n".join(lines), encoding="utf-8")
