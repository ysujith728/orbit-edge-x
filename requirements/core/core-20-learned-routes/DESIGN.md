# CORE-20 — Design

Location: `orbit_edge/routes/`.

| Boundary | Design |
|---|---|
| Input | Completed arrivals and operator reviews |
| Output | `RouteSuggestion`: route, shortest, usual and longest time, and number of journeys |
| Shared types | [Communication contracts](../../../architecture/contracts.md) |

Keep the decision logic free of network and clock calls, so that tests can supply both. The live system connects it afterwards.

[PRD](PRD.md) · [Logic](LOGIC.md) · [Test cases](TEST-CASES.md) · [Build notes](BUILD-NOTES.md)
