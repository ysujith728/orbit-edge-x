# Implementation roadmap

Dates are the team's proposed targets, with Review 1 tentatively on 6–7 January 2027. Final college review dates are unknown; target a complete reproducible project by 12 February and allow a week of buffer.

## Changes on 30 December 2026

- Main use case: campus and event safety with phone cameras.
- New cores for Review 1: phone cameras (C13), missing arrival (C14), ask the cameras (C15) and what-if (C16).
- C09 and INT-02 moved before Review 1 so that the live map can be shown.
- After Review 1, the order is: matching people across cameras (C10) to make alerts work in crowds, moving cameras after a failure (INT-04), then Head election (C12).

## Milestones

| Milestone | Contents | Due | State |
|---|---|---|---|
| [M01](https://github.com/ysujith728/orbit-edge-x/milestone/1) | CORE-01, 03, 04 | 27 December | Complete |
| [M02](https://github.com/ysujith728/orbit-edge-x/milestone/2) | CORE-05 to CORE-08 | 2 January | Complete |
| **[M03, Review 1](https://github.com/ysujith728/orbit-edge-x/milestone/3)** | CORE-02, 09, 13 to 16, INT-01, INT-02 | 7 January | Software merged. Physical checks left in CORE-02, 13, 14, 15 and INT-01 |
| [M04](https://github.com/ysujith728/orbit-edge-x/milestone/4) | CORE-10, 11 | 16 January | After Review 1 |
| [M05](https://github.com/ysujith728/orbit-edge-x/milestone/5) | CORE-12, INT-03 | 23 January | After Review 1 |
| [M06](https://github.com/ysujith728/orbit-edge-x/milestone/6) | INT-04 | 27 January | After Review 1 |
| [M07](https://github.com/ysujith728/orbit-edge-x/milestone/7) | INT-05 | 3 February | After Review 1 |
| [M08](https://github.com/ysujith728/orbit-edge-x/milestone/8) | INT-06 | 12 February | After Review 1 |

CORE-02 moved from M01 to M03 because its last check, a consented real video, is part of the 4 January run.

## Phase schedule

| Dates | Parallel work | Exit gate |
|---|---|---|
| Dec 19–20 | All: agree scope, hardware/cameras, contracts, local clone and smoke test | Each member runs starter and accepts assigned core |
| Dec 21–24 | Sujith C01; Vignesh C03; Bhavith C02; Harshith C04 | Node/capability and telemetry fixtures, real Linux/Windows hardware survey |
| Dec 25–27 | Bhavith C02 + Harshith C04 finish; Sujith C05, Vignesh C07 start | Video or fixture inference and HTTP measured independently |
| Dec 28–Jan 2 | Sujith C05; Bhavith C06; Vignesh C07; Harshith C08 | Four independent algorithm/reliability demonstrations; reviewed PRs |
| Dec 30 | C13 to C16, live map, NanoMQ trial and one-computer INT-01 merged | Demo, outage and detection checks recorded |
| Dec 31–Jan 2 | All: run the demo, fill in hardware, read papers | Demo works on every laptop |
| Jan 3–4 | Sujith leads the physical INT-01 run; all assist | Two phones and two laptops, labelled walks, failure timing |
| Jan 5 | All: report rehearsal, evidence check and backup | Nine review sections prepared; evidence status verified |
| Jan 6–7 | Review 1 | Live proof, architecture, research gap, testbed and failure analysis |
| Jan 8–16 | Sujith alert tuning from the walks; Bhavith C10; Vignesh C11; Harshith C12 | Alert accuracy, global association, adaptation and leader independent fixtures |
| Jan 17–23 | Bhavith INT-03, Vignesh supports; Harshith C12 | Live topology/scheduler and multi-camera tests; quorum sandbox |
| Jan 24–27 | Harshith INT-04, others support | Real eligible offload, policy and timeout/replay |
| Jan 28–Feb 3 | Sujith INT-05, Harshith reviews | Quorum and disconnected local recovery |
| Feb 4–12 | Vignesh INT-06, all collect experiments | Matched baselines and measured fault results, complete demo |
| Feb 13–19 | All: bug fixes, report, slides and presentation practice | Submission-ready package (internal buffer) |

## Dependencies

```mermaid
flowchart LR
    C01[C01 Cluster] --> I01[INT-01 Review slice]
    C02[C02 Inference] --> I01
    C03[C03 Telemetry] --> I01
    C04[C04 Transport] --> I01
    C13[C13 Phones] --> I01
    C14[C14 Missing arrival] --> I01
    C15[C15 Search] --> I01
    C16[C16 What-if] --> I01
    C05 --> C14
    C07 --> C16
    C08 --> I01
    C09 --> I01
    I02 --> I01
    C01 --> I02[INT-02 Scheduler/UI]
    C03 --> I02
    C07[C07 Scheduling] --> I02
    C09[C09 UI] --> I02
    C02 --> I03[INT-03 Tracking]
    C06[C06 Tracking] --> I03
    C05[C05 Handover] --> I03
    C10[C10 Identity] --> I03
    C14 --> I03
    C04 --> I04[INT-04 Edge rescue]
    C07 --> I04
    C02 --> I04
    C05 --> I04
    C11[C11 Profiles] --> I04
    C08[C08 Outbox] --> I04
    C13 --> I04
    C16 --> I04
    I03 --> I04
    C12[C12 Quorum] --> I05[INT-05 Recovery]
    C08 --> I05
    C01 --> I05
    C09 --> I05
    I04 --> I05
    I01 --> I06[INT-06 Benchmark]
    I02 --> I06
    I03 --> I06
    I04 --> I06
    I05 --> I06
    C11 --> I06
```

Every feature core has fixture-based entry points so the connectors do not block individual work. Integration owners coordinate peer modules, track regressions and own verification rather than duplicating the component code.

## Workload balancing

| Member | Independently owned | Integration lead | Review writing |
|---|---|---|---|
| Sujith | C01, C05, C09, C13, C14, C15, C16 | INT-01, INT-05 | Problem, architecture, testbed |
| Bhavith | C02, C06, C10 | INT-03 | Camera literature, analytics metrics and prototype |
| Vignesh | C03, C07, C11 | INT-02, INT-06 | Services, resource management and experiments |
| Harshith | C04, C08, C12 | INT-04 | Deployment, LF Edge and failure analysis |

Bhavith retains core AI ownership while Sujith owns topology and predictive handover, Vignesh owns quality control/profile selection and Harshith owns transport/offload execution; this limits Bhavith's scope to capture, inference, tracking and association. All participate in research, architecture, implementation, experimentation and document review.

Stretch items: collaborative verification using second inference opinion; sleep/wake compute reservation only (keep camera capture and health online); expanded benchmark and controlled Chaos Lab. Consider these after reliable integrated core and record separate acceptance cases before implementation.
