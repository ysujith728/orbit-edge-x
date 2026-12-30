# INT-06 — Design

Location: `orbit_edge/benchmarks/`.

| Boundary | Design |
|---|---|
| Input | Consented clips, labels and the finished system |
| Output | Result files, charts, the final report and a tagged release |
| Shared types | [Communication contracts](../../../architecture/contracts.md) |

Keep the decision logic free of network and clock calls, so that tests can supply both. The live system connects it afterwards.

[PRD](PRD.md) · [Logic](LOGIC.md) · [Test cases](TEST-CASES.md) · [Build notes](BUILD-NOTES.md)
