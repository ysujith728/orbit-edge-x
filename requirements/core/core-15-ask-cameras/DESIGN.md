# CORE-15 — Design

Implementation location: `orbit_edge/search/`. It runs and is tested without the other modules.

| Boundary | Design |
|---|---|
| Input | A short question, and `TrackEvent` records with a colour name |
| Output | `Sighting` list, laptops that answered, laptops that did not, and words that were not used |
| Consumer | CORE-09 question box, INT-01 |
| Shared types | [Communication contracts](../../../architecture/contracts.md) |
