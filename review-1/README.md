# Review 1 package

**6 and 7 January 2027 (tentative).** New to the project? Read the [project guide](../docs/GUIDE.md) first.

**Our project in one sentence:** phones become safety cameras, and nearby laptops analyse the video together, notice when someone does not arrive where expected, and keep working through failures without the cloud.

**Start with the [field guide](field-guide.md)** for the three-minute demo, a testbed diagram, the 20-walk comparison, network measurement windows and failure drills. The [CORE-09 update](https://github.com/ysujith728/orbit-edge-x/pull/76) contains the dashboard and the offline scoring tool.

![Control room with a missed arrival on generated input](../docs/images/edge-watch.png)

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

The live system exchanges HTTP records. We tested **NanoMQ** separately with a real broker as the LF Edge experiment. The [assessment](../research/lf-edge.md) compares EVE, EdgeX, Open Horizon, eKuiper and Fledge.

## Who does what before Review 1

**Sujith finishes all remaining code, fixes and integration.** Everyone else checks, measures and presents. This keeps the code stable before the review.

| Member | Job | Also read |
|---|---|---|
| **Sujith** | Fixes and integration, the physical run (INT-01), run reports, own hardware row | Shi, Satyanarayanan, VideoEdge, camera topology paper |
| **Bhavith** | Label the 20 walks. Check detections on a consented clip and choose one marked example (issue #3) | Chameleon, ReXCam, collaborative camera paper, Loy |
| **Vignesh** | Check the scheduler changes (PR #46 and PR #68). Explain the CPU saving and network numbers | VideoStorm, DIVA |
| **Harshith** | Lead the failure demo. Repeat the NanoMQ test between two laptops with Sujith | Raft, LF Edge pages |
| **Everyone** | Run the demo, fill in the hardware table, practise every section | The [project guide](../docs/GUIDE.md) |

## Countdown

| Date | Work |
|---|---|
| 31 December to 2 January | Hardware table, paper reading, demo on every laptop, `live check` on both demo laptops |
| 3 to 4 January | Physical run with phones and laptops. Save the results |
| 5 January | **No more code changes except urgent fixes.** Finish slides, rehearse twice, record a backup video |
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
- [x] Control room, alert reviews, quiet-scene CPU time experiment and automatic report
- [x] Eleven acceptance checks pass on one computer with `python -m orbit_edge.live rehearse`
- [x] Detector measured on 150 labelled photographs. Search with pictures, live video and Ghost View
- [x] Network saving, network failures and NanoMQ measured between isolated computers (containers)
- [ ] Room projector check, and one traffic pair on two real laptops
- [ ] Physical phones and two laptops, guided by `python -m orbit_edge.live field-check`
- [ ] Hardware table complete
- [ ] Papers read and verified by the assigned member
- [ ] Slides and backup recording
