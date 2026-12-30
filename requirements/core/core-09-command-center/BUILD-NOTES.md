# CORE-09 — Build notes

Status: Standalone acceptance reviewed and merged · owner Sujith · assigned peer reviewer Vignesh

| Date | Commit / PR | Evidence (command, test, result) | Blocker / next step |
|---|---|---|---|
| 2026-12-19 | — | Specification initialized; implementation pending | Start independent fixture and module skeleton |
| 2026-12-19 | [PR #23](https://github.com/ysujith728/orbit-edge-x/pull/23), `3d61e22`, `b701002` | Windows/Node 24.13.1; 13 Vitest tests, TypeScript/Vite build, 5 headless Chrome browser tests, 36 existing Python tests passed; [dashboard CI](https://github.com/ysujith728/orbit-edge-x/actions/runs/50515660053) and Python 3.11/3.13 CI passed | Peer review; integrated Head/event adapter through INT-02 and recovery through INT-05 |
| 2026-12-19 | [PR #23](https://github.com/ysujith728/orbit-edge-x/pull/23), review fix `872ace4`, merged `e8034a1` | 23 dashboard unit tests, 5 browser tests, TypeScript/Vite production build, 76 combined Python tests and 3 unittest checks passed. [Dashboard CI](https://github.com/ysujith728/orbit-edge-x/actions/runs/50517387417) and [Python CI](https://github.com/ysujith728/orbit-edge-x/actions/runs/50517387473) passed. Owner-authorized review and merge; issue #10 closed | INT-02/INT-05 await their other prerequisite cores |
| 2026-12-30 | [PR #34](https://github.com/ysujith728/orbit-edge-x/pull/34), [PR #52](https://github.com/ysujith728/orbit-edge-x/pull/52) | Live map, alerts, search and what-if. 30 unit and 6 browser tests passed. Checked against a running Head at desktop and phone sizes | Moving-task lines after INT-04 |
| 2026-12-30 | [PR #65](https://github.com/ysujith728/orbit-edge-x/pull/65) | Control room with Watch, System and Results pages. 38 unit and 8 browser tests passed. Checked against a running Head in light, dark and phone layouts. Chart colours passed a colour-blindness check | Projector check in the review room |

## Reproduction and observations

Use `main` at or after merged commit `e8034a1`. In `dashboard`, run `npm ci`, `npm test`, `npm run build`, `npx playwright install chromium`, `npm run test:e2e` and `npm run dev`. Browser tests verified 1–5 workers/cameras, unavailable GPU, stale data, no leader, event-gap and disconnect recovery, mode isolation, mock live API/event stream and a 390px-wide mobile layout without horizontal overflow. Desktop and mobile fixture views were visually inspected. Review fixes address synchronous reconnect cleanup, duplicate open callbacks, removed inventory, equal/older telemetry, clock skew, chronological bounded activity and invalid API origins. Actual Head and camera data, browser-to-Head authorization, preview policy and integration remain pending; fixture measurements are explicitly labeled.
