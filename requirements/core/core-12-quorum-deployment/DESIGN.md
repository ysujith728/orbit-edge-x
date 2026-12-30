# CORE-12 — Design

Location: `orbit_edge/election/`.

| Boundary | Design |
|---|---|
| Input | Three voter addresses and Head candidates |
| Output | `Leadership`: Head address, term number and lease expiry |
| Shared types | [Communication contracts](../../../architecture/contracts.md) |

Keep the decision logic free of network and clock calls, so that tests can supply both. The live system connects it afterwards.

[PRD](PRD.md) · [Logic](LOGIC.md) · [Test cases](TEST-CASES.md) · [Build notes](BUILD-NOTES.md)
