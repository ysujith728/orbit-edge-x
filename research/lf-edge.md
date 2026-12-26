# LF Edge assessment

The instructor requested exploring LF Edge projects and applying a suitable one where applicable. Reference materials: [Project EVE](https://lfedge.org/projects/eve/), [LF Edge project catalogue](https://lfedge.org/our-projects/), [Growth projects](https://lfedge.org/our-projects/#tab-growth-projects), and [User & deployment studies](https://lfedge.org/resources/user-deployment-studies/).

## LF Edge Portfolio Evaluation (Impact, Growth, and Deployment Studies)

| Candidate | LF Edge Stage / Focus | Relevance to Multi-Camera Edge Analytics (from LF Edge studies) | Decision for ORBIT-EDGE X |
|---|---|---|---|
| **[NanoMQ](https://lfedge.org/projects/nanomq/)** | Growth / Lightweight edge MQTT messaging broker | Ultralightweight, multi-threaded MQTT broker built for constrained edge nodes; integrates with event pipelines without JVM/heavy broker overhead | **Selected (`CORE-04`):** Optional bounded event-transport adapter alongside direct HTTP |
| **[eKuiper](https://lfedge.org/projects/ekuiper/)** | Growth / Lightweight edge streaming & SQL rule engine | Aggregates/filters high-rate edge telemetry and metadata streams locally before upstream forwarding | **Optional future extension:** Could summarize per-node telemetry windows; custom Python scheduler remains separate |
| **[Project EVE (EVE-OS)](https://lfedge.org/projects/eve/)** | Impact (Stage 3) / Bare-metal Type-1 hypervisor & "Edge Containers" | Zero-trust/zero-touch edge OS supporting VMs, OCI containers, A/B rollback, and autonomous offline operation when controller connectivity drops | **Architectural inspiration (not flashed for Review 1):** Adapts EVE's declarative control and offline autonomy principles on top of existing student Windows/Linux laptops without requiring bare-metal OS re-imaging |
| **[EdgeX Foundry](https://lfedge.org/our-projects/)** | Impact (Stage 3) / Modular IoT & Edge Video Analytics microservices | LF Edge user deployment studies demonstrate ONVIF camera ingestion + local AI inference microservices (safety/object detection) avoiding raw video backhaul | **Architectural alignment:** Validates ORBIT-EDGE X's local detection + compact metadata pattern; full Go/Docker EdgeX microservice bus is heavier than needed for a 4-laptop Python prototype |
| **[Open Horizon](https://lfedge.org/our-projects/)** | Impact (Stage 3) / Autonomous fleet workload orchestration | Retail and smart-city case studies show policy-driven container rollout across large fleets | **Reference for Phase 3/4 packaging:** Too fleet-centric for sub-second cross-camera task scheduling and handover; informative for repeatable deployment (`CORE-12`) |
| **[Fledge](https://lfedge.org/our-projects/)** | Impact (Stage 3) / Industrial data collection & south-north pipelines | Suited to industrial SCADA/sensor ingestion and predictive maintenance | **Not selected:** Lower fit for real-time multi-camera video analytics and peer task placement |

*(Note: Projects like Baetyl have moved to Emeritus status in the LF Edge lifecycle and are not considered for active adoption.)*

## Why NanoMQ + Architectural Adaptation Fit Review 1

1. **Direct Tool Adoption (`NanoMQ` in `CORE-04`):** Keeps the shared telemetry and detection envelope transport-independent. Implement the direct HTTP adapter first, then add the **NanoMQ** MQTT adapter with a defined topic map (`orbit/nodes/{node_id}/telemetry`), bounded reconnects, and unique event IDs while keeping scheduling decisions under Head authority.
2. **Design Adaptation from `Project EVE` & `EdgeX` Deployment Studies:**
   - Like **EdgeX** video-analytics case studies, ORBIT-EDGE X runs object detection at the edge laptop near the camera source and emits compact JSON metadata rather than raw video streams.
   - Like **EVE-OS**, Workers maintain autonomous local execution and durable local queues when disconnected from the controller, while avoiding EVE-OS bare-metal hypervisor flashing so the project runs natively across mixed Windows and Linux team laptops.

## Proposed Verification Experiment (`CORE-04`)

Compare 1,000 identical metadata events under direct HTTP versus NanoMQ-backed MQTT across three repeated trials on the approved LAN:
- Measure delivery ratio, p95 round-trip/ack delay, receiver processing time, transferred bytes, and CPU/RAM footprint of the broker and edge nodes.
- Capture broker outage and reconnect behavior, recording version, endpoint auth, and access settings.

**Review 1 Deliverable Boundary:** Explain the LF Edge selection and architecture (Sections 4 & 5); demonstrate the NanoMQ path if installed and tested on the LAN, otherwise demonstrate the verified HTTP prototype and present the NanoMQ adapter as the planned `CORE-04` trial. Do not claim bare-metal EVE-OS deployment until tested on spare hardware.
