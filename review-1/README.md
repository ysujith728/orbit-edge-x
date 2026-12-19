# Review 1 package | 6–7 January 2027 (tentative)

Use this page as the report index and presentation checklist. The instructor image lists nine sections. Include each section in the report, presentation and evidence log. Updated 19 December after initial standalone implementation and review.

| # | Expected section | Prepared material | Primary owner | Evidence still required |
|---|---|---|---|---|
| 1 | Problem description and objectives | [Problem and objectives](01-problem.md), [SOR](../requirements/SOR.md) | Sujith | Team agreement and scope defense |
| 2 | Literature survey and research gap | [Research survey](../research/literature.md) | Bhavith | Each member verifies assigned sources and gap |
| 3 | Services and performance metrics | [Evaluation protocol](../research/evaluation.md), [SOR](../requirements/SOR.md) | Vignesh | Measurement script or sample output |
| 4 | Analysis and selection of architecture | [Architecture](../architecture/README.md), [LF Edge](../research/lf-edge.md) | Sujith | Explain alternatives and selected architecture |
| 5 | Initial development, deployment and maintenance plan | [Deployment](../architecture/deployment.md), [Roadmap](../implementation-plan/roadmap.md) | Harshith | Host inventory, deployment commands, container trial if ready |
| 6 | Preliminary resource management analysis | [Resource management](../architecture/resource-management.md), [real sampler evidence](../docs/progress/module-1/vignesh.md) | Vignesh | Integrated latency sample and constraints justification |
| 7 | Proposed testbed architecture | [Testbed block diagram](../architecture/deployment.md#experimental-layout) | Sujith | Device matrix, actual LAN layout and source IDs |
| 8 | Initial prototyping and experimentation | [Demo and evidence](08-prototype.md) | All | Physical LAN run and local camera/analytics if ready |
| 9 | Preliminary failure analysis | [Deployment failure analysis](../architecture/deployment.md#failure-analysis) | Harshith | Preliminary failure observation, recovery idea and limits |

## Review countdown

- Dec 20: ownership, hardware survey and contract freeze.
- Dec 24: standalone registry and telemetry fixtures; independent work reviewed.
- Dec 27: local video processing + transport evidence, literature notes and LF Edge trial plan.
- Jan 2: tracking, handover, scheduler and outbox fixture evidence.
- Jan 4: INT-01 physical LAN vertical slice, actual resource measurements and failure observation.
- Jan 5: freeze slides/report, rehearse and preserve backup logs/recording.

## Presentation outline (10–12 minutes, time subject to instructor)

1. Problem, objectives and research gap.
2. Service list, metrics and architectural decision, followed by L0/L1 and testbed diagram.
3. Development and deployment approach, LF Edge fit and resource model.
4. Live prototype: worker generates/captures data, processes at edge, sends event and Head displays receipt. If ready, show registered nodes/real telemetry; show actual output. Distinguish physical and synthetic.
5. Failure demonstration (invalid token or interrupted connection), measured observations, limitations and next milestones.

## Evidence checklist

- [x] Proposed architecture, requirements, planning, metrics and failure analysis
- [x] Single-host starter runnable and tested
- [x] Sujith's standalone cluster, handover and dashboard core PRs reviewed and merged; see [prototype evidence](08-prototype.md)
- [ ] Verified individual literature notes and citations
- [ ] Physical-node inventory and remaining members' independent core PR links
- [ ] Two-laptop proof with logs, annotated capture result if available
- [ ] Resource and communication measurements, preliminary failure observation
- [ ] Rehearsed slides/report and backup evidence from known-good run
