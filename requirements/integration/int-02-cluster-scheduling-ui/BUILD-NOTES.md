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

## Repeatable acceptance

```sh
python -m pip install -r requirements-dev.txt
python -m orbit_edge.integration.scheduling_acceptance --output acceptance.json
```

On 21 December 2026, two worker subprocesses reported actual host telemetry. The first maintained six queued synthetic 1024-pixel-square frames while the second had no queue. The Head selected the second worker under pressure. After that process stopped, it was observed offline after 5,657 ms and the next task selected the first worker. The WebSocket activity and fresh HTTP snapshot preserved the decision IDs. A new session restored the second worker to active. The JSON report records topology, observed worker states, acknowledgements and both decisions.

The same worker can run on a second laptop through an existing, approved SSH connection. From the worker laptop, forward a free local port to the Head loopback port using `ssh -N -o ExitOnForwardFailure=yes -L 127.0.0.1:18765:127.0.0.1:8765 <head-ssh-alias>`. Keep the dashboard on the Head and run the remote worker with `--head-port 18765`, its own persistent ID, logical endpoint port, and credentials. Check the machines' clocks before the run. Stop the remote worker after observing placement and confirm the Head reports stale membership. Then restart the worker and reconnect the browser. Record both revisions, hardware, the transport topology, event/decision IDs, and the observed timing. Keep credentials out of the evidence.

Physical two-laptop evidence remains open under #15. The verified subprocess and browser tests cover the integration changes for code review.
