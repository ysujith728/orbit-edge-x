# Task board — initial assignment

As of 19 December 2026. Starter and Vignesh's resource monitor pass the full test suite. Dates are internal deadlines.

GitHub tracking: [all issues](https://github.com/ysujith728/orbit-edge-x/issues) · [milestones](https://github.com/ysujith728/orbit-edge-x/milestones). Individual implementation deadlines remain in this board and each issue; milestone dates track the shared delivery gate.

| ID | GitHub issue | Milestone | Work | Owner | Reviewer | Target | Status |
|---|---|---|---|---|---|---|---|
| [CORE-01](../requirements/core/core-01-cluster-membership/PRD.md) | [#2](https://github.com/ysujith728/orbit-edge-x/issues/2) | [M01](https://github.com/ysujith728/orbit-edge-x/milestone/1) | Node registration and heartbeat registry | Sujith | Harshith | 2026-12-24 | [Draft PR #20](https://github.com/ysujith728/orbit-edge-x/pull/20); CI passed |
| [CORE-02](../requirements/core/core-02-camera-inference/PRD.md) | [#3](https://github.com/ysujith728/orbit-edge-x/issues/3) | [M01](https://github.com/ysujith728/orbit-edge-x/milestone/1) | Capture and local object detection | Bhavith | Vignesh | 2026-12-27 | Planned |
| [CORE-03](../requirements/core/core-03-resource-monitoring/PRD.md) | [#4](https://github.com/ysujith728/orbit-edge-x/issues/4) | [M01](https://github.com/ysujith728/orbit-edge-x/milestone/1) | Real resource sample collection and capability profiling | Vignesh | Sujith | 2026-12-24 | Foundation merged; extend app metrics/profile |
| [CORE-04](../requirements/core/core-04-communication-peer/PRD.md) | [#5](https://github.com/ysujith728/orbit-edge-x/issues/5) | [M01](https://github.com/ysujith728/orbit-edge-x/milestone/1) | HTTP transport, optional NanoMQ adapter and peer execution interface | Harshith | Bhavith | 2026-12-27 | Planned |
| [CORE-05](../requirements/core/core-05-handover-context/PRD.md) | [#6](https://github.com/ysujith728/orbit-edge-x/issues/6) | [M02](https://github.com/ysujith728/orbit-edge-x/milestone/2) | Topology-based handover hints | Sujith | Bhavith | 2027-01-02 | [Draft PR #21](https://github.com/ysujith728/orbit-edge-x/pull/21); CI passed |
| [CORE-06](../requirements/core/core-06-local-tracking/PRD.md) | [#7](https://github.com/ysujith728/orbit-edge-x/issues/7) | [M02](https://github.com/ysujith728/orbit-edge-x/milestone/2) | Local tracking with short-lived IDs | Bhavith | Sujith | 2027-01-02 | Planned |
| [CORE-07](../requirements/core/core-07-placement-forecast/PRD.md) | [#8](https://github.com/ysujith728/orbit-edge-x/issues/8) | [M02](https://github.com/ysujith728/orbit-edge-x/milestone/2) | Forecast and explainable placement | Vignesh | Harshith | 2027-01-02 | Planned |
| [CORE-08](../requirements/core/core-08-offline-outbox/PRD.md) | [#9](https://github.com/ysujith728/orbit-edge-x/issues/9) | [M02](https://github.com/ysujith728/orbit-edge-x/milestone/2) | Durable event storage and replay | Harshith | Sujith | 2027-01-02 | Planned |
| [CORE-09](../requirements/core/core-09-command-center/PRD.md) | [#10](https://github.com/ysujith728/orbit-edge-x/issues/10) | [M04](https://github.com/ysujith728/orbit-edge-x/milestone/4) | Dynamic topology and event-driven operations UI | Sujith | Vignesh | 2027-01-16 | [Draft PR #23](https://github.com/ysujith728/orbit-edge-x/pull/23); CI passed |
| [CORE-10](../requirements/core/core-10-global-association/PRD.md) | [#11](https://github.com/ysujith728/orbit-edge-x/issues/11) | [M04](https://github.com/ysujith728/orbit-edge-x/milestone/4) | Cross-camera ephemeral identity | Bhavith | Sujith | 2027-01-16 | Planned |
| [CORE-11](../requirements/core/core-11-adaptive-profile/PRD.md) | [#12](https://github.com/ysujith728/orbit-edge-x/issues/12) | [M04](https://github.com/ysujith728/orbit-edge-x/milestone/4) | Adaptive quality and benchmark instrumentation | Vignesh | Bhavith | 2027-01-16 | Planned |
| [CORE-12](../requirements/core/core-12-quorum-deployment/PRD.md) | [#13](https://github.com/ysujith728/orbit-edge-x/issues/13) | [M05](https://github.com/ysujith728/orbit-edge-x/milestone/5) | Replicated Head authority and repeatable deployment | Harshith | Sujith | 2027-01-23 | Planned |
| [INT-01](../requirements/integration/int-01-review-vertical-slice/PRD.md) | [#14](https://github.com/ysujith728/orbit-edge-x/issues/14) | [M03](https://github.com/ysujith728/orbit-edge-x/milestone/3) | Two laptops, actual source/fixture, worker metadata and telemetry via real transport | Sujith | Harshith | 2027-01-04 | Planned |
| [INT-02](../requirements/integration/int-02-cluster-scheduling-ui/PRD.md) | [#15](https://github.com/ysujith728/orbit-edge-x/issues/15) | [M05](https://github.com/ysujith728/orbit-edge-x/milestone/5) | Live resource and scheduling view | Vignesh | Sujith | 2027-01-20 | Planned |
| [INT-03](../requirements/integration/int-03-collaborative-tracking/PRD.md) | [#16](https://github.com/ysujith728/orbit-edge-x/issues/16) | [M05](https://github.com/ysujith728/orbit-edge-x/milestone/5) | Local detection→tracking→identity→handover chain | Bhavith | Sujith | 2027-01-22 | Planned |
| [INT-04](../requirements/integration/int-04-edge-rescue/PRD.md) | [#17](https://github.com/ysujith728/orbit-edge-x/issues/17) | [M06](https://github.com/ysujith728/orbit-edge-x/milestone/6) | Actual eligible peer task and adaptive fallback | Harshith | Vignesh | 2027-01-27 | Planned |
| [INT-05](../requirements/integration/int-05-fault-recovery/PRD.md) | [#18](https://github.com/ysujith728/orbit-edge-x/issues/18) | [M07](https://github.com/ysujith728/orbit-edge-x/milestone/7) | Quorum leadership + offline local workers + dashboard recovery | Sujith | Harshith | 2027-02-03 | Planned |
| [INT-06](../requirements/integration/int-06-benchmark-release/PRD.md) | [#19](https://github.com/ysujith728/orbit-edge-x/issues/19) | [M08](https://github.com/ysujith728/orbit-edge-x/milestone/8) | Matched baselines, failure and scalability runs, final report/demo | Vignesh | Bhavith | 2027-02-12 | Planned |

## Daily update template

- ID / owner / status: planned, active, blocked, review, accepted.
- Today's completed changes (commit/PR link).
- Tomorrow's work and blockers.
- Contract or evidence change, affected members and resolution date.
