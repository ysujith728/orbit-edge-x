# INT-03 — Design

Location: `orbit_edge/live/` with CORE-10.

| Boundary | Design |
|---|---|
| Input | CORE-02, CORE-05, CORE-06, CORE-10, CORE-14 and CORE-18 |
| Output | Live alerts for the right person, and a measured score |
| Shared types | [Communication contracts](../../../architecture/contracts.md) |

Keep the decision logic free of network and clock calls, so that tests can supply both. The live system connects it afterwards.

[PRD](PRD.md) · [Logic](LOGIC.md) · [Test cases](TEST-CASES.md) · [Build notes](BUILD-NOTES.md)
