# CORE-05 — Processing logic

1. Validate static camera adjacency, synthetic trackevent sequence and labeled next camera. Reject malformed or unsupported versions without corrupting existing state.
2. Represent directed camera edges with transit-time ranges and configurable exit zones. On track exit, rank adjacent camera using direction, timing and historical transition frequencies. Expire hints and suppress duplicates. Feed scheduler with optional hint independent of model.
3. Produce candidate camera, confidence, predicted arrival, expiry with identity, timing and clear status as applicable.
4. Record component observations and errors for downstream acceptance. Return explicit unavailable/rejected outcomes for applicable failures.
