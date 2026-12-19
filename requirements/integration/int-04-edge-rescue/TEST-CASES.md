# INT-04 — Acceptance checks

Apply bounded load, offload real selected task, record payload/latency/reason, disconnect peer and prove local fallback + replay; verify timeout/duplicate result handling.

- Confirm both sides process the same correlation IDs and compatible contract version.
- Record actual output and failed cases; no simulated event is reported as physical hardware proof.
- File cross-component regressions against the relevant owner and rerun the gate after fixes.
