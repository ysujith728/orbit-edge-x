# INT-04 — Design

Location: `orbit_edge/rescue/`.

| Boundary | Design |
|---|---|
| Input | Laptop status, camera list and scheduler decision |
| Output | `CameraAssignment`: camera, laptop, epoch and reason. `TaskResult` for second opinions |
| Shared types | [Communication contracts](../../../architecture/contracts.md) |

Keep the decision logic free of network and clock calls, so that tests can supply both. The live system connects it afterwards.

[PRD](PRD.md) · [Logic](LOGIC.md) · [Test cases](TEST-CASES.md) · [Build notes](BUILD-NOTES.md)
