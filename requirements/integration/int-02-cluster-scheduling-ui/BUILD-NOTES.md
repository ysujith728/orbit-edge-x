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

## Actual host samples on loopback

For a separate-process run, set `ORBIT_TESTBED_JOIN_TOKEN` to the same locally generated value in the Head and its workers. Set an independent `ORBIT_TESTBED_NODE_TOKEN` of at least 16 characters in each worker terminal. Start the Head with:

```sh
python -m orbit_edge.integration.scheduling_demo --worker-input
```

Then start workers in two other terminals with distinct configured IDs, logical endpoint ports, and credentials:

```sh
python -m orbit_edge.integration.scheduling_worker --node-id actual-a --worker-port 8766 --samples 8
python -m orbit_edge.integration.scheduling_worker --node-id actual-b --worker-port 8767 --samples 1
```

The worker mode reports actual CPU and RAM and measures the built-in synthetic frame detector and loopback HTTP time. For placement, post a v1 task to `/v1/placement` using the Head enrollment credential and a deadline within 30 seconds. The [loopback test](../../../tests/integration/test_scheduling_view.py) shows the request fields and checks matching telemetry and placement IDs. The local endpoint reserves and reports placement. Executing assigned work is a separate integration gate.

Two worker processes reported 1.4% and 1.2% host CPU in the local trial. The Head selected actual-a and subsequently excluded actual-b with `inactive_or_stale_heartbeat` after its single heartbeat aged out. The 47 integration, scheduler, and telemetry tests passed locally. A separate Microsoft Edge run displayed a synthetic worker-b placement and displayed a fresh placement after a local Head restart, using the existing Command Center reconnect behavior.

The fixture generates synthetic worker measurements, pressures and tasks. Worker-input mode uses actual host measurements from one machine. Its HTTP service is loopback-only. Separate laptops, real detector workload and transport acceptance across the LAN remain pending, so this integration stays in review as a draft.
