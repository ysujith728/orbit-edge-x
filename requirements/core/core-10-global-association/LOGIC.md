# CORE-10 — Processing logic

1. Validate stored trackevent fixtures, camera adjacency and arrival windows. Reject malformed or unsupported versions without corrupting existing state.
2. Restrict matching to topology/time candidates, compare label/appearance and temporal consistency, reject ambiguous matches; maintain TTL maps and provisional IDs. Start with controlled object markers or reproducible appearance descriptors; evaluate before adding heavier ReID.
3. Produce globaltrack id, association confidence and journey events with identity, timing and clear status as applicable.
4. Record component observations and errors for downstream acceptance. Return explicit unavailable/rejected outcomes for applicable failures.
