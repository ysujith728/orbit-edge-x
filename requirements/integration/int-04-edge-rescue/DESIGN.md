# INT-04 — Design and interfaces

Integrate C04 + C07 + C05 + C11 + C02 + C08 (+ INT-03 hints). Use the [shared contracts](../../../architecture/contracts.md) and preserve component ownership.

Wire scheduler decision to peer executor and profile policy, return task result only for current attempt and epoch. Persist emitted outcomes; local fallback if remote cost or timeout exceeds benefit.

Require component commit references and a reproducible test environment. Run fixture and physical/network modes separately where applicable.
