# Core specification index

Review 1 modules are finished in software. Modules marked **After Review 1** have full specifications with examples, targets, a dated plan and risks.

Each standalone feature core can be developed using fixtures immediately. Later dates represent capacity/priority, not a requirement to wait for another feature branch. Integrate after both sides pass their contract tests. Every folder contains PRD, DESIGN, LOGIC, TEST-CASES, and BUILD-NOTES.

## Feature cores

| ID | Owner | Reviewer | Due | Phase | Module |
|---|---|---|---|---|---|
| [CORE-01](core/core-01-cluster-membership/PRD.md) | Sujith | Harshith | 2026-12-24 | Review 1 | Node registration and heartbeat registry |
| [CORE-02](core/core-02-camera-inference/PRD.md) | Bhavith | Vignesh | 2027-01-04 | Review 1 | Capture and local object detection |
| [CORE-03](core/core-03-resource-monitoring/PRD.md) | Vignesh | Sujith | 2026-12-24 | Review 1 | Real resource sample collection and capability profiling |
| [CORE-04](core/core-04-communication-peer/PRD.md) | Harshith | Bhavith | 2026-12-27 | Review 1 | HTTP transport, optional NanoMQ adapter and peer execution interface |
| [CORE-05](core/core-05-handover-context/PRD.md) | Sujith | Bhavith | 2027-01-02 | Review 1 | Topology-based handover hints |
| [CORE-06](core/core-06-local-tracking/PRD.md) | Bhavith | Sujith | 2027-01-02 | Review 1 | Local tracking with short-lived IDs |
| [CORE-07](core/core-07-placement-forecast/PRD.md) | Vignesh | Harshith | 2027-01-02 | Review 1 | Forecast and explainable placement |
| [CORE-08](core/core-08-offline-outbox/PRD.md) | Harshith | Sujith | 2027-01-02 | Review 1 | Durable event storage and replay |
| [CORE-09](core/core-09-command-center/PRD.md) | Sujith | Vignesh | 2027-01-04 | Review 1 | Command Center and live map |
| [CORE-10](core/core-10-global-association/PRD.md) | Bhavith | Sujith | 2027-01-16 | After Review 1 | Match the same person across cameras |
| [CORE-11](core/core-11-adaptive-profile/PRD.md) | Vignesh | Bhavith | 2027-01-16 | After Review 1 | Adjust picture quality under pressure |
| [CORE-12](core/core-12-quorum-deployment/PRD.md) | Harshith | Sujith | 2027-01-19 | After Review 1 | Choose a new Head automatically |
| [CORE-13](core/core-13-phone-camera/PRD.md) | Sujith | Bhavith | 2027-01-04 | Review 1 | Phone cameras as live streams |
| [CORE-14](core/core-14-missing-arrival/PRD.md) | Sujith | Bhavith | 2027-01-04 | Review 1 | Missing arrival alert |
| [CORE-15](core/core-15-ask-cameras/PRD.md) | Sujith | Vignesh | 2027-01-04 | Review 1 | Search records on every laptop |
| [CORE-16](core/core-16-what-if/PRD.md) | Sujith | Vignesh | 2027-01-04 | Review 1 | Failure rehearsal |
| [CORE-17](core/core-17-wake-next-camera/PRD.md) | Sujith | Vignesh | 2027-01-04 | Review 1 | Wake the next camera |
| [CORE-18](core/core-18-alert-review/PRD.md) | Sujith | Harshith | 2027-01-04 | Review 1 | Alert log, reviews and run report |
| [CORE-19](core/core-19-secure-network/PRD.md) | Sujith | Harshith | 2027-01-16 | After Review 1 | Encrypted connections and one key per laptop |
| [CORE-20](core/core-20-learned-routes/PRD.md) | Vignesh | Sujith | 2027-01-23 | After Review 1 | Learn walking times between cameras |

## Integration cores

| ID | Owner | Reviewer | Due | Phase | Prerequisites |
|---|---|---|---|---|---|
| [INT-01](integration/int-01-review-vertical-slice/PRD.md) | Sujith | Harshith | 2027-01-04 | Review 1 | C01 to C09 + C13 to C18 + INT-02 |
| [INT-02](integration/int-02-cluster-scheduling-ui/PRD.md) | Vignesh | Sujith | 2027-01-04 | Review 1 | C01 + C03 + C07 + C09 |
| [INT-03](integration/int-03-collaborative-tracking/PRD.md) | Bhavith | Sujith | 2027-01-22 | After Review 1 | INT-01 + C10 + C18 |
| [INT-04](integration/int-04-edge-rescue/PRD.md) | Harshith | Vignesh | 2027-01-27 | After Review 1 | INT-01 + C04 + C07 + C13 + C16 + C19 |
| [INT-05](integration/int-05-fault-recovery/PRD.md) | Sujith | Harshith | 2027-02-03 | After Review 1 | INT-04 + C08 + C12 + C19 |
| [INT-06](integration/int-06-benchmark-release/PRD.md) | Vignesh | Bhavith | 2027-02-12 | After Review 1 | INT-01 to INT-05 + C11 + C17 + C18 |
