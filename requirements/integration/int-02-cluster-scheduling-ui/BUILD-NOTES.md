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

The two-laptop evidence below completes the physical acceptance run.

## Two-laptop hotspot acceptance — 2026-12-21

Sujith merged [PR #29](https://github.com/ysujith728/orbit-edge-x/pull/29). The Windows Head ran main at `2f3f3aa`, alongside worker A (20 logical cores, 15.6 GiB RAM). Worker B ran from its main checkout on a second Windows laptop (22 logical cores, 31.6 GiB RAM, Python 3.11). Its exact SHA was not recorded separately. The laptops exchanged real host telemetry over SSH on a phone hotspot using synthetic pixel frames.

Use the worker-input Head and SSH commands above. Start worker A with `--fixture-backlog 6 --fixture-size 1024`. Start worker B with `--head-port 18765 --node-id laptop-b-hotspot --worker-port 8767 --samples 300`. Submit to `/v1/placement` before stopping B, after B becomes offline, and after restarting B with the same node token. Reconnect the dashboard in Live API mode.

- 14:18:22 UTC. Both active, A queue 6 and B queue 0. B selected. Estimated completion 31 ms for B and 203 ms for A.
- 14:19:47 UTC. After Ctrl+C, B was offline and rejected for `inactive_or_stale_heartbeat`. A selected.
- 14:22:52 UTC. B rejoined, reported v1 acknowledgements and fresh telemetry, and was selected again. Decision ID `4c5f9137-32d7-47bb-a4fe-184c3f3a3c9e` matched the dashboard activity entry.
- A fresh Edge dashboard connection recovered the same decision. Navigation plus resnapshot took 164 ms. This is browser wall time. Physical task execution latency and exact offline detection time were not measured.

An initial HTTP 409 came from the worker clock being about 52 s behind. After synchronization and a subsecond adjustment, samples were accepted. For repeats, check both clocks because future timestamps are rejected. All 94 pytest tests and the 20-event starter demo passed. The raw snapshots and screenshot stay local. See [issue #15](https://github.com/ysujith728/orbit-edge-x/issues/15) for correlation IDs and the acceptance record.
