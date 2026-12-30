# Implementation roadmap

Dates are the team's proposed targets, with Review 1 tentatively on 6–7 January 2027. Final college review dates are unknown; target a complete reproducible project by 12 February and allow a week of buffer.

## The plan in short

**Until Review 1** the goal is one reliable, well-measured demonstration. The [field guide](../review-1/field-guide.md) assigns the coverage review, independent walk labels, paired resource measurements and recovery drills. Freeze the demo revision by 2 January, collect physical evidence by 4 January and rehearse twice on 5 January.

**After Review 1** each member builds in their own area, in this order of value:

1. **Work with groups** (CORE-10, INT-03). Today a different person can count as the arrival. This is our biggest weakness.
2. **Survive a lost laptop** (CORE-12, INT-04, INT-05). Cameras move and a new Head is chosen.
3. **Be safe to use** (CORE-19). Connections are encrypted.
4. **Improve with use** (CORE-11, CORE-20). Quality and walking times adjust from measurements.
5. **Prove it** (INT-06). Compare with simpler designs and report honestly.

## Who builds what after Review 1

| Member | Area | 8 to 16 January | 17 to 23 January | 24 January to 3 February | 4 to 12 February |
|---|---|---|---|---|---|
| **Sujith** | Coordination, prediction, dashboard | CORE-19 encryption | Worker side of INT-04, helps INT-03 | **INT-05** any single failure | Release and demo |
| **Bhavith** | Camera AI | **CORE-10** same person | **INT-03** groups | Labelled clips for INT-06 | Accuracy results |
| **Vignesh** | Resources and measurement | CORE-11 picture quality, and [prove or replace the CPU forecast](https://github.com/ysujith728/orbit-edge-x/issues/69) | CORE-20 learned times | Replay command for INT-06 | **INT-06** comparison |
| **Harshith** | Network and reliability | CORE-12 new Head (to 19 January) | INT-04 from 20 January | **INT-04** camera rescue, then helps INT-05 | Failure results |

Nobody leads two modules at the same time. Reviewers are listed in each specification.

## Decision points

| Date | Question | If the answer is no |
|---|---|---|
| 16 January | Does the CPU forecast beat "no change"? | Use the simpler method and report it |
| 16 January | Does CORE-10 match two people reliably? | Keep the "not sure" rule and demonstrate with few walkers |
| 19 January | Does a new Head take over in 15 s on three laptops? | Keep the fixed Head, and demonstrate saved records and a manual restart |
| 27 January | Does a real camera move? | Show the rehearsal and report what blocked the move |
| 3 February | Are new features finished? | **Stop adding features** and measure what works |

## Milestones

| Milestone | Contents | Due | State |
|---|---|---|---|
| [M01](https://github.com/ysujith728/orbit-edge-x/milestone/1) | CORE-01, 03, 04 | 27 December | Complete |
| [M02](https://github.com/ysujith728/orbit-edge-x/milestone/2) | CORE-05 to CORE-08 | 2 January | Complete |
| **[M03, Review 1](https://github.com/ysujith728/orbit-edge-x/milestone/3)** | CORE-02, 09, 13 to 18, INT-01, INT-02 | 7 January | Software merged. Physical checks left in CORE-02, 13, 14, 15, 17, 18 and INT-01 |
| [M04](https://github.com/ysujith728/orbit-edge-x/milestone/4) | CORE-10, 11, 19 | 16 January | After Review 1 |
| [M05](https://github.com/ysujith728/orbit-edge-x/milestone/5) | CORE-12, CORE-20, INT-03 | 23 January | After Review 1 |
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
| Jan 8–16 | Sujith C19; Bhavith C10; Vignesh C11; Harshith C12 (to Jan 19) | Encrypted links, matching, picture quality and election tested alone |
| Jan 17–23 | Bhavith INT-03; Vignesh C20; Harshith C12, then INT-04; Sujith INT-04 worker side | Group walks measured, three-laptop election measured |
| Jan 24–27 | Harshith INT-04; Sujith supports; Bhavith labels clips; Vignesh replay command | A phone moves to another laptop in 5 trials |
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
    C17[C17 Wake camera] --> I01
    C18[C18 Alert log] --> I01
    C18 --> C20[C20 Learned routes]
    C18 --> I03
    C19[C19 Encryption] --> I04
    C19 --> I05
    C05 --> C14
    C07 --> C16
    C08 --> I01
    C09 --> I01
    I02 --> I01
    C01 --> I02[INT-02 Scheduler/UI]
    C03 --> I02
    C07[C07 Scheduling] --> I02
    C09[C09 UI] --> I02
    I01 --> I03[INT-03 Groups]
    C06[C06 Tracking] --> I01
    C05[C05 Handover] --> I01
    C10[C10 Identity] --> I03
    C04 --> I04[INT-04 Edge rescue]
    C07 --> I04
    I01 --> I04
    C08[C08 Outbox] --> I05
    C13 --> I04
    C16 --> I04
    C12[C12 Quorum] --> I05[INT-05 Recovery]
    I04 --> I05
    I01 --> I06[INT-06 Benchmark]
    I02 --> I06
    I03 --> I06
    I04 --> I06
    I05 --> I06
    C11[C11 Picture quality] --> I06
    C17 --> I06
    C18 --> I06
    C20 -. optional comparison .-> I06
```

Every feature core has fixture-based entry points so the connectors do not block individual work. Integration owners coordinate peer modules, track regressions and own verification rather than duplicating the component code.

## Workload balancing

| Member | Independently owned | Integration lead | Review writing |
|---|---|---|---|
| Sujith | C01, C05, C09, C13 to C19 | INT-01, INT-05 | Problem, architecture, testbed |
| Bhavith | C02, C06, C10 | INT-03 | Camera literature, analytics metrics and prototype |
| Vignesh | C03, C07, C11, C20 | INT-02, INT-06 | Services, resource management and experiments |
| Harshith | C04, C08, C12 | INT-04 | Deployment, LF Edge and failure analysis |

Bhavith retains core AI ownership while Sujith owns topology and predictive handover, Vignesh owns quality control/profile selection and Harshith owns transport/offload execution; this limits Bhavith's scope to capture, inference, tracking and association. All participate in research, architecture, implementation, experimentation and document review.

Ideas for later, only after INT-06: a third camera site, an app for volunteers, and discovering unknown routes.
