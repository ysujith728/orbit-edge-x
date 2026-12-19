# INT-05 — Acceptance checks

Kill leader, verify majority election and stale command rejection. Lose majority, verify freeze and local events; restore and replay, ensure duplicate count and cleanup.

- Confirm both sides process the same correlation IDs and compatible contract version.
- Record actual output and failed cases; no simulated event is reported as physical hardware proof.
- File cross-component regressions against the relevant owner and rerun the gate after fixes.
