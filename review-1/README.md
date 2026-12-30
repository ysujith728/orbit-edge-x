# Review 1 package

**6 and 7 January 2027 (tentative).** New to the project? Read the [project guide](../docs/GUIDE.md) first.

**Our project in one sentence:** phones become safety cameras, and nearby laptops analyse the video together, notice when someone does not arrive where expected, and keep working through failures without the cloud.

## The nine required sections

| # | Section | Where it is | Presenter | Status |
|---|---|---|---|---|
| 1 | Problem description and objectives | [Problem](01-problem.md) | Sujith | Ready |
| 2 | Literature survey and research gap | [Literature](../research/literature.md) | Bhavith | Written. Each member must still read and verify their papers |
| 3 | Services and performance metrics | [Services and metrics](03-services-metrics.md) | Vignesh | Ready. Some measurements pending |
| 4 | Architecture analysis and selection | [Architecture](../architecture/README.md), [LF Edge](../research/lf-edge.md) | Sujith | Ready |
| 5 | Development, deployment and maintenance plan | [Deployment](../architecture/deployment.md), [Roadmap](../implementation-plan/roadmap.md) | Harshith | Ready. Docker tested, k3s decision explained |
| 6 | Resource management analysis | [Resource management](../architecture/resource-management.md) | Vignesh | Ready |
| 7 | Testbed architecture | [Testbed](../architecture/deployment.md#experimental-layout), [Hardware](hardware-inventory.md) | Sujith | **Three laptops still to be filled in** |
| 8 | Prototype and experiments | [Prototype](08-prototype.md) | Bhavith | Works on one computer. **Physical phones and two laptops pending** |
| 9 | Failure analysis | [Failures](09-failure-analysis.md) | Harshith | Ready |

LF Edge, which sir asked us to apply: we **use NanoMQ** and tested it with a real broker. We compared EVE, EdgeX, Open Horizon, eKuiper and Fledge and explain why they were not chosen.

## What each member must finish

| Member | Before Review 1 |
|---|---|
| Sujith | Lead the two-laptop phone run. Check your row in the hardware table. Read Shi, Satyanarayanan, VideoEdge and the camera topology paper |
| Bhavith | Test detection on a consented clip and save an annotated example (issue #3). Record labelled walks. Read Chameleon, ReXCam, the collaborative camera paper and Loy |
| Vignesh | Measure network and CPU during the run. Review the scheduler change (PR #46). Read VideoStorm and DIVA |
| Harshith | Fill in hardware. Repeat the NanoMQ test between two laptops. Rehearse the failure demo. Read Raft and the LF Edge pages |
| Everyone | Fill in your laptop in the hardware table and practise explaining every section |

## Countdown

| Date | Work |
|---|---|
| 31 December to 2 January | Hardware table, paper reading, one-computer demo on every laptop |
| 3 to 4 January | Physical run with phones and laptops. Save the results |
| 5 January | Finish slides, rehearse twice, record a backup video |
| 6 to 7 January | Review 1 |

## Suggested 12-minute presentation

1. The staircase example and the problem (1.5 min, Sujith)
2. Existing research and our gap (1.5 min, Bhavith)
3. Services and how we measure them (1.5 min, Vignesh)
4. Why a hybrid edge design, and why NanoMQ (1.5 min, Sujith and Harshith)
5. Resource management and testbed (1.5 min, Vignesh)
6. **Live demonstration** (3 min, Bhavith and Sujith)
7. Failures, limits and next steps (1.5 min, Harshith)

## Final checklist

- [x] All nine sections written
- [x] One-computer demo, dashboard, Head outage test and real NanoMQ test
- [x] Real YOLO tested on photographs sent as live streams
- [ ] Physical phones and two laptops
- [ ] Hardware table complete
- [ ] Papers read and verified by the assigned member
- [ ] Slides and backup recording
