# CORE-16 — Design

Implementation location: `orbit_edge/whatif/`. It runs and is tested without the other modules.

| Boundary | Design |
|---|---|
| Input | Current laptops, their measurements and their cameras |
| Output | For each camera: where it would go, or why it would be lost |
| Consumer | CORE-09 button, INT-01, later INT-04 |
| Shared types | [Communication contracts](../../../architecture/contracts.md) |
