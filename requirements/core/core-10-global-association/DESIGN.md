# CORE-10 — Design

Location: `orbit_edge/identity/`.

| Boundary | Design |
|---|---|
| Input | Finished and active tracks with descriptions, and waiting arrivals |
| Output | `Association`: arrival, matched track or none, score, decision and reason |
| Shared types | [Communication contracts](../../../architecture/contracts.md) |

Keep the decision logic free of network and clock calls, so that tests can supply both. The live system connects it afterwards.

[PRD](PRD.md) · [Logic](LOGIC.md) · [Test cases](TEST-CASES.md) · [Build notes](BUILD-NOTES.md)
