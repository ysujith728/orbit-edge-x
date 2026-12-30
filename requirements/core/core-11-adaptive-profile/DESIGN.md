# CORE-11 — Design

Location: `orbit_edge/policy/`.

| Boundary | Design |
|---|---|
| Input | CPU, queue, detection time, camera pace and the measured profiles |
| Output | `ProfilePolicy`: camera, picture size, reason and expiry |
| Shared types | [Communication contracts](../../../architecture/contracts.md) |

Keep the decision logic free of network and clock calls, so that tests can supply both. The live system connects it afterwards.

[PRD](PRD.md) · [Logic](LOGIC.md) · [Test cases](TEST-CASES.md) · [Build notes](BUILD-NOTES.md)
