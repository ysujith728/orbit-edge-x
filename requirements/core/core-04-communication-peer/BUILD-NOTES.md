# CORE-04 — Build notes

Status: Merged; LAN trial pending · owner Harshith · peer reviewer Bhavith

| Date | Commit / PR | Evidence (command, test, result) | Blocker / next step |
|---|---|---|---|
| 2026-12-19 | — | Specification initialized; implementation pending | Start independent fixture and module skeleton |
| 2026-12-26 | [PR #40](https://github.com/ysujith728/orbit-edge-x/pull/40) | HTTP transport, peer tasks and MQTT adapter merged with 11 tests | Real broker |
| 2026-12-30 | [PR #51](https://github.com/ysujith728/orbit-edge-x/pull/51) | Real NanoMQ 0.25.7 in Docker, one computer, 3 trials of 1,000 records: 3,000 of 3,000 delivered by both transports. See the [LF Edge assessment](../../../research/lf-edge.md) | Two-laptop and broker-failure trials |
| 2027-01-02 | `integration/int-01-isolated-trials` | HTTP and NanoMQ between three containers on one computer: 3,000 of 3,000 delivered by both. Broker restart: 2 of 1,500 confirmed records lost | Two physical laptops, optional (#14) |
