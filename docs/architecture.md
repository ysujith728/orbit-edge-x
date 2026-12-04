# ORBIT-EDGE X Architecture

This document is the working architecture outline. Update it as implementation decisions are validated.

## Roles

- **Head Node:** cluster membership, scheduling, resource aggregation, control-plane state, global tracking coordination, monitoring.
- **Worker Node:** local video processing, local tracking, resource telemetry, bounded task execution, persistent event buffering.
- **Standby candidate:** eligible to become Head after consensus-based leader election.

## Control plane and data plane

- **Control plane:** node registration, heartbeat, task assignment, configuration, leader election, cluster state.
- **Data plane:** video inference, tracking, compact metadata exchange, task outputs, buffered synchronization.

The Head Node must not become the only machine performing video inference. Workers should retain safe local operation during temporary control-plane disconnection.

## Failure assumptions

The first implementation should handle one worker failure and one primary-head failure in separate experiments. Leader election requires a quorum; the design must not allow multiple active leaders during a network partition.

## Research comparisons

1. Centralized processing.
2. Independent edge processing.
3. Static Head/Worker scheduling.
4. Resource-aware scheduling without prediction.
5. Proposed predictive, adaptive and fault-tolerant orchestration.
