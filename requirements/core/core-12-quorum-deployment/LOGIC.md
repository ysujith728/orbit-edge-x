# CORE-12 — Processing logic

1. Validate three-voter sandbox/etcd test cluster, fake worker and assignment fixtures. Reject malformed or unsupported versions without corrupting existing state.
2. Use existing consensus implementation, validate lease with atomic compare-and-swap; persist assignment with revision-based fence. Reject stale epoch at worker and stop new global assignments without quorum. Provide Compose for compatible services, native camera setup and bounded fault controls.
3. Produce leader lease, epoch, persisted authoritative assignments, deploy/health scripts with identity, timing and clear status as applicable.
4. Record component observations and errors for downstream acceptance. Return explicit unavailable/rejected outcomes for applicable failures.
