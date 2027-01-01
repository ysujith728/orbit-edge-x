# Task board

**Updated 2 January 2027.** All software for Review 1 is finished and merged. The remaining checks need real phones, a second laptop, people or the review room. They are collected in one issue, [#14](https://github.com/ysujith728/orbit-edge-x/issues/14), so that one session finishes Review 1.

**Done on 1 and 2 January:** a review of the whole codebase with fixes, one-command acceptance checks (`python -m orbit_edge.live rehearse`), search with pictures, Ghost View, detector accuracy on labelled photographs, and network, failure and transport trials between isolated computers. Results are in the [prototype page](../review-1/08-prototype.md).

**Next:** the physical session by 4 January, guided by `python -m orbit_edge.live field-check`.

GitHub tracking: [all issues](https://github.com/ysujith728/orbit-edge-x/issues) · [milestones](https://github.com/ysujith728/orbit-edge-x/milestones). Individual implementation deadlines remain in this board and each issue; milestone dates track the shared delivery gate.

| ID | GitHub issue | Milestone | Work | Owner | Reviewer | Target | Status |
|---|---|---|---|---|---|---|---|
| [CORE-01](../requirements/core/core-01-cluster-membership/PRD.md) | [#2](https://github.com/ysujith728/orbit-edge-x/issues/2) | [M01](https://github.com/ysujith728/orbit-edge-x/milestone/1) | Node registration and heartbeat registry | Sujith | Harshith | 2026-12-24 | Accepted — [PR #20 merged](https://github.com/ysujith728/orbit-edge-x/pull/20); CI passed |
| [CORE-02](../requirements/core/core-02-camera-inference/PRD.md) | [#3](https://github.com/ysujith728/orbit-edge-x/issues/3) | [M03](https://github.com/ysujith728/orbit-edge-x/milestone/3) | Capture and local object detection | Bhavith | Vignesh | 2027-01-04 (moved from 2026-12-27) | Merged, [PR #38](https://github.com/ysujith728/orbit-edge-x/pull/38). YOLO checked on photographs. **Active:** Bhavith verifies it on real phone video and decides whether it works |
| [CORE-03](../requirements/core/core-03-resource-monitoring/PRD.md) | [#4](https://github.com/ysujith728/orbit-edge-x/issues/4) | [M01](https://github.com/ysujith728/orbit-edge-x/milestone/1) | Real resource sample collection and capability profiling | Vignesh | Sujith | 2026-12-24 | Accepted — [PR #27 merged](https://github.com/ysujith728/orbit-edge-x/pull/27); CI passed |
| [CORE-04](../requirements/core/core-04-communication-peer/PRD.md) | [#5](https://github.com/ysujith728/orbit-edge-x/issues/5) | [M01](https://github.com/ysujith728/orbit-edge-x/milestone/1) | HTTP transport, optional NanoMQ adapter and peer execution interface | Harshith | Bhavith | 2026-12-27 | Accepted, [PR #40](https://github.com/ysujith728/orbit-edge-x/pull/40). Real NanoMQ broker tested, [PR #51](https://github.com/ysujith728/orbit-edge-x/pull/51) |
| [CORE-05](../requirements/core/core-05-handover-context/PRD.md) | [#6](https://github.com/ysujith728/orbit-edge-x/issues/6) | [M02](https://github.com/ysujith728/orbit-edge-x/milestone/2) | Topology-based handover hints | Sujith | Bhavith | 2027-01-02 | Accepted — [PR #21 merged](https://github.com/ysujith728/orbit-edge-x/pull/21); CI passed |
| [CORE-06](../requirements/core/core-06-local-tracking/PRD.md) | [#7](https://github.com/ysujith728/orbit-edge-x/issues/7) | [M02](https://github.com/ysujith728/orbit-edge-x/milestone/2) | Local tracking with short-lived IDs | Bhavith | Sujith | 2027-01-02 | Accepted, [PR #39](https://github.com/ysujith728/orbit-edge-x/pull/39) |
| [CORE-07](../requirements/core/core-07-placement-forecast/PRD.md) | [#8](https://github.com/ysujith728/orbit-edge-x/issues/8) | [M02](https://github.com/ysujith728/orbit-edge-x/milestone/2) | Forecast and explainable placement | Vignesh | Harshith | 2027-01-02 | Accepted, [PR #26](https://github.com/ysujith728/orbit-edge-x/pull/26). Fixes [PR #46](https://github.com/ysujith728/orbit-edge-x/pull/46) and [PR #68](https://github.com/ysujith728/orbit-edge-x/pull/68), Vignesh to look over. Forecast benefit unproven, [#69](https://github.com/ysujith728/orbit-edge-x/issues/69) |
| [CORE-08](../requirements/core/core-08-offline-outbox/PRD.md) | [#9](https://github.com/ysujith728/orbit-edge-x/issues/9) | [M02](https://github.com/ysujith728/orbit-edge-x/milestone/2) | Durable event storage and replay | Harshith | Sujith | 2027-01-02 | Accepted, [PR #41](https://github.com/ysujith728/orbit-edge-x/pull/41) |
| [CORE-09](../requirements/core/core-09-command-center/PRD.md) | [#10](https://github.com/ysujith728/orbit-edge-x/issues/10) | [M03](https://github.com/ysujith728/orbit-edge-x/milestone/3) | Command Center and live map | Sujith | Vignesh | 2027-01-04 | Accepted, [PR #34](https://github.com/ysujith728/orbit-edge-x/pull/34). Control room [PR #65](https://github.com/ysujith728/orbit-edge-x/pull/65) |
| [CORE-10](../requirements/core/core-10-global-association/PRD.md) | [#11](https://github.com/ysujith728/orbit-edge-x/issues/11) | [M04](https://github.com/ysujith728/orbit-edge-x/milestone/4) | Match the same person across cameras | Bhavith | Sujith | 2027-01-16 | Planned |
| [CORE-11](../requirements/core/core-11-adaptive-profile/PRD.md) | [#12](https://github.com/ysujith728/orbit-edge-x/issues/12) | [M04](https://github.com/ysujith728/orbit-edge-x/milestone/4) | Adjust picture quality under pressure | Vignesh | Bhavith | 2027-01-16 | After Review 1, open as [PR #35](https://github.com/ysujith728/orbit-edge-x/pull/35) |
| [CORE-12](../requirements/core/core-12-quorum-deployment/PRD.md) | [#13](https://github.com/ysujith728/orbit-edge-x/issues/13) | [M05](https://github.com/ysujith728/orbit-edge-x/milestone/5) | Choose a new Head automatically | Harshith | Sujith | 2027-01-19 | Planned |
| [CORE-13](../requirements/core/core-13-phone-camera/PRD.md) | [#42](https://github.com/ysujith728/orbit-edge-x/issues/42) | [M03](https://github.com/ysujith728/orbit-edge-x/milestone/3) | Phone cameras as live streams | Sujith | Bhavith | 2027-01-04 | Merged, [PR #47](https://github.com/ysujith728/orbit-edge-x/pull/47). Physical phone pending |
| [CORE-14](../requirements/core/core-14-missing-arrival/PRD.md) | [#43](https://github.com/ysujith728/orbit-edge-x/issues/43) | [M03](https://github.com/ysujith728/orbit-edge-x/milestone/3) | Missing arrival alert | Sujith | Bhavith | 2027-01-04 | Merged, [PR #48](https://github.com/ysujith728/orbit-edge-x/pull/48). Labelled walks pending |
| [CORE-15](../requirements/core/core-15-ask-cameras/PRD.md) | [#44](https://github.com/ysujith728/orbit-edge-x/issues/44) | [M03](https://github.com/ysujith728/orbit-edge-x/milestone/3) | Ask the cameras | Sujith | Vignesh | 2027-01-04 | Merged, [PR #49](https://github.com/ysujith728/orbit-edge-x/pull/49). Real colour check pending |
| [CORE-16](../requirements/core/core-16-what-if/PRD.md) | [#45](https://github.com/ysujith728/orbit-edge-x/issues/45) | [M03](https://github.com/ysujith728/orbit-edge-x/milestone/3) | What-if failure rehearsal | Sujith | Vignesh | 2027-01-04 | Merged, [PR #50](https://github.com/ysujith728/orbit-edge-x/pull/50). Accepted. INT-04 compares it with a real failure |
| [CORE-17](../requirements/core/core-17-wake-next-camera/PRD.md) | [#58](https://github.com/ysujith728/orbit-edge-x/issues/58) | [M03](https://github.com/ysujith728/orbit-edge-x/milestone/3) | Wake the next camera | Sujith | Vignesh | 2027-01-04 | Merged, [PR #62](https://github.com/ysujith728/orbit-edge-x/pull/62), [PR #64](https://github.com/ysujith728/orbit-edge-x/pull/64), [PR #66](https://github.com/ysujith728/orbit-edge-x/pull/66). Physical walks pending |
| [CORE-18](../requirements/core/core-18-alert-review/PRD.md) | [#59](https://github.com/ysujith728/orbit-edge-x/issues/59) | [M03](https://github.com/ysujith728/orbit-edge-x/milestone/3) | Alert log, reviews and run report | Sujith | Harshith | 2027-01-04 | Merged, [PR #63](https://github.com/ysujith728/orbit-edge-x/pull/63), [PR #64](https://github.com/ysujith728/orbit-edge-x/pull/64). Physical report pending |
| [CORE-19](../requirements/core/core-19-secure-network/PRD.md) | [#60](https://github.com/ysujith728/orbit-edge-x/issues/60) | [M04](https://github.com/ysujith728/orbit-edge-x/milestone/4) | Encrypted connections and one key per laptop | Sujith | Harshith | 2027-01-16 | Planned |
| [CORE-20](../requirements/core/core-20-learned-routes/PRD.md) | [#61](https://github.com/ysujith728/orbit-edge-x/issues/61) | [M05](https://github.com/ysujith728/orbit-edge-x/milestone/5) | Learn walking times between cameras | Vignesh | Sujith | 2027-01-23 | Planned |
| [INT-01](../requirements/integration/int-01-review-vertical-slice/PRD.md) | [#14](https://github.com/ysujith728/orbit-edge-x/issues/14) | [M03](https://github.com/ysujith728/orbit-edge-x/milestone/3) | Live edge slice: phones, laptops, Head and dashboard | Sujith | Harshith | 2027-01-04 | **Active.** Works on one computer, [PR #53](https://github.com/ysujith728/orbit-edge-x/pull/53). Physical phones and two laptops pending |
| [INT-02](../requirements/integration/int-02-cluster-scheduling-ui/PRD.md) | [#15](https://github.com/ysujith728/orbit-edge-x/issues/15) | [M03](https://github.com/ysujith728/orbit-edge-x/milestone/3) | Live resource and scheduling view | Vignesh | Sujith | 2027-01-04 | Accepted, [PR #36](https://github.com/ysujith728/orbit-edge-x/pull/36). Two-laptop evidence recorded |
| [INT-03](../requirements/integration/int-03-collaborative-tracking/PRD.md) | [#16](https://github.com/ysujith728/orbit-edge-x/issues/16) | [M05](https://github.com/ysujith728/orbit-edge-x/milestone/5) | Reliable alerts with several people | Bhavith | Sujith | 2027-01-22 | After Review 1. Needs CORE-10 |
| [INT-04](../requirements/integration/int-04-edge-rescue/PRD.md) | [#17](https://github.com/ysujith728/orbit-edge-x/issues/17) | [M06](https://github.com/ysujith728/orbit-edge-x/milestone/6) | Camera rescue: another laptop takes over | Harshith | Vignesh | 2027-01-27 | After Review 1. Needs CORE-19 |
| [INT-05](../requirements/integration/int-05-fault-recovery/PRD.md) | [#18](https://github.com/ysujith728/orbit-edge-x/issues/18) | [M07](https://github.com/ysujith728/orbit-edge-x/milestone/7) | Survive any single failure | Sujith | Harshith | 2027-02-03 | After Review 1. Needs CORE-12, CORE-19 and INT-04 |
| [INT-06](../requirements/integration/int-06-benchmark-release/PRD.md) | [#19](https://github.com/ysujith728/orbit-edge-x/issues/19) | [M08](https://github.com/ysujith728/orbit-edge-x/milestone/8) | Final measurements and release | Vignesh | Bhavith | 2027-02-12 | After Review 1. Draft [PR #30](https://github.com/ysujith728/orbit-edge-x/pull/30) |

## M03 follow-up work

Everything left is in [#14](https://github.com/ysujith728/orbit-edge-x/issues/14). The other M03 issues were closed on 2 January with their software checks done, and their physical checks moved there.

| Who | Target (IST) | Part of the session |
|---|---|---|
| Everyone | 4 Jan | `field-check` with two phones and two laptops, own hardware row |
| Sujith and Bhavith | 4 Jan | 20 labelled walks |
| Bhavith | 4 Jan | YOLO on a consented phone clip, 30 pictures labelled by hand, Ghost View on a phone |
| Vignesh | 4 Jan | One pair of traffic windows between two laptops, projector check with Sujith |
| Harshith | 4 Jan | Time the laptop and Head outages. Optional NanoMQ between two laptops |

INT-03 through INT-06 remain subject to the [core index](../requirements/README.md).

## Daily update template

- ID / owner / status: planned, active, blocked, review, accepted.
- Today's completed changes (commit/PR link).
- Tomorrow's work and blockers.
- Contract or evidence change, affected members and resolution date.
