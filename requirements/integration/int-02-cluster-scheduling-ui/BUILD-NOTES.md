# INT-02 — Build notes

Loopback integration verified · owner Vignesh · reviewer Sujith

The adapter composes the real membership registry (CORE-01), extended telemetry (`1037242`, CORE-03), scheduler (`4f825e4`, CORE-07), and the existing Command Center API contract (CORE-09). It projects a snapshot plus bounded ordered deltas, preserves decision and task IDs, and uses milliseconds and decimal-MB-to-bytes conversion at the boundary.

Run from the repository root:

```sh
python -m pip install -r requirements-dev.txt -r requirements/dashboard-integration.txt
python -m pytest -q tests/integration/test_scheduling_view.py
python -m orbit_edge.integration.scheduling_demo
```

In a second terminal, run `npm ci` and `npm run dev` from `dashboard/`, open the local Vite address, and select **Live API**. The API listens on `127.0.0.1:8765` by default. The fixture registers a second logical worker, increases pressure on the first, then pauses and restores the second worker's heartbeats. Decisions appear under recent activity.

On 21 December 2026, two integration tests passed on Windows/Python 3.11 with aiohttp 3.14.5. The in-process scenario selected the second worker under pressure, excluded it on drain, then stopped placement after both heartbeats expired. The loopback test consumed ordered WebSocket deltas, verified the same decision ID in the scheduler and activity event, disconnected, and recovered the activity from a fresh snapshot on reconnect.

The worker measurements and task are synthetic. The read-only dashboard server is loopback-only. A physical LAN run still requires worker-side telemetry submission bound to an authenticated membership session and actual worker timing/heartbeat evidence. This draft keeps that acceptance gate open.
