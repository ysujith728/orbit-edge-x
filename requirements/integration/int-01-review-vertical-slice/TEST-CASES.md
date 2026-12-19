# INT-01 — Acceptance checks

Start Head and worker, send 20 events, inspect identities and telemetry; reject wrong token; capture timing, exact topology and actual camera vs fixture mode.

- Confirm both sides process the same correlation IDs and compatible contract version.
- Record actual output and failed cases; no simulated event is reported as physical hardware proof.
- File cross-component regressions against the relevant owner and rerun the gate after fixes.
