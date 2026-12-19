# Problem description and objectives

Continuous camera inference consumes CPU/GPU time, memory, and bandwidth. Sending every camera frame to a single central server can increase latency and concentrate failure risk. Independent edge laptops preserve locality but have unequal capacity, limited cross-camera context and poor automatic load sharing. Static hierarchies may not react to changing workloads, intermittent links or controller loss.

**Problem:** How can heterogeneous commodity edge nodes autonomously coordinate computation and multi-camera analytics while maintaining low delay, bounded traffic and useful service under connectivity and controller failures?

**Objectives**

1. Develop discoverable, authenticated worker membership and resource monitoring.
2. Process camera data locally and collaborate using compact track metadata.
3. Forecast short-term demand, estimate placement and transfer costs, adapt inference and offload eligible tasks.
4. Predict cross-camera handover and evaluate its usefulness for proactive compute placement.
5. Continue permitted local work during disconnection and recover committed control state through quorum-based leadership.
6. Observe real system state through a command center and evaluate against centralized, independent and static approaches.

Use a controlled academic testbed of consented clips or marked objects. The framework targets ordinary laptops with an approved LAN, no mandatory cloud processing, and variable hardware. Research success is evidence of measured trade-offs in latency, throughput, traffic, quality and continuity.
