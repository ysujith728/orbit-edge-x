# LF Edge assessment

The instructor requested exploring LF Edge projects and applying a suitable one when useful. Reference materials: [Project EVE](https://lfedge.org/projects/eve/), [project catalogue](https://lfedge.org/our-projects/), [growth projects](https://lfedge.org/our-projects/#tab-growth-projects) and [deployment studies](https://lfedge.org/resources/user-deployment-studies/).

| Candidate | Fit for ORBIT-EDGE X | Decision |
|---|---|---|
| [NanoMQ](https://lfedge.org/projects/nanomq/) | Lightweight MQTT messaging for resource-constrained edge nodes; topic-based metadata/telemetry, integrates with streaming tools | Selected for bounded event-transport experiment |
| [eKuiper](https://lfedge.org/projects/ekuiper/) | Lightweight streaming rules and aggregations over event streams | Optional extension for per-node telemetry windows; custom scheduler remains separate |
| [Project EVE](https://lfedge.org/projects/eve/) | Edge virtualization, secure infrastructure and workload lifecycle, with multi-node capabilities | Evaluate for deployment on spare VM/compatible hardware later; existing laptop OS, webcam and limited time favor native development |
| [Fledge](https://lfedge.org/projects/fledge/) | Industrial data collection, processing and integration pipelines | Useful for sensor extension, lower priority for multi-camera inference and custom orchestration |

## Proposed adoption (CORE-04)

Keep telemetry and track event envelope independent of transport. Implement HTTP adapter first; add NanoMQ-backed MQTT adapter with topic map, bounded reconnect and unique event IDs. Keep control decisions under Head authorization. Compare identical 1,000 metadata events under direct HTTP versus brokered transport with three repeated trials on approved LAN. Measure delivery ratio, p95 round-trip or ack delay, receiver processing, bytes if available and CPU/RAM of broker and nodes. Capture broker outage and reconnect behavior. Use tested version and configuration, record endpoint authentication and access settings.

Review 1 deliverable: explain LF Edge selection and architecture, demonstrate MQTT path if installed and tested, otherwise show the HTTP prototype and report adapter as planned. Do not claim LF Edge deployment until it runs. Target CORE-04 trial by Dec 27 and post-review follow-up if versions or devices are blocked. NanoMQ adoption remains contingent on the measured operational cost; neither broker nor virtualization is required for standalone core development.
