# CORE-19 — Design

Location: `orbit_edge/security/`.

| Boundary | Design |
|---|---|
| Input | Site name and laptop names |
| Output | One setup file per laptop, and a list of allowed laptops |
| Shared types | [Communication contracts](../../../architecture/contracts.md) |

Keep the decision logic free of network and clock calls, so that tests can supply both. The live system connects it afterwards.

[PRD](PRD.md) · [Logic](LOGIC.md) · [Test cases](TEST-CASES.md) · [Build notes](BUILD-NOTES.md)
