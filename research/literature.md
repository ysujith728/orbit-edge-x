# Literature survey and research gap

This is an initial literature review for Review 1. Read and verify each primary paper before formal submission, and relate each claim to the ORBIT-EDGE X experiment rather than claiming novelty from component combination.

| Reference | Approach | Relevant limitation / question for our testbed | ORBIT-EDGE X response |
|---|---|---|---|
| Shi et al. (2016), [Edge Computing: Vision and Challenges](https://doi.org/10.1109/JIOT.2016.2579198) | Edge computation near data sources and deployment challenges | General architecture leaves application-specific coordination open | Hybrid Head-worker, local processing and explicit traffic metrics |
| Satyanarayanan (2017), [The Emergence of Edge Computing](https://doi.org/10.1109/MC.2017.9) | Cloudlets and compute locality | Our laptop cluster requires local autonomy without assuming a nearby cloudlet always available | Offline data plane and local compute discovery |
| Zhang et al. (2017), [VideoStorm, NSDI](https://www.usenix.org/conference/nsdi17/technical-sessions/presentation/zhang) | Profile resource-quality options and schedule live video analytics | How does profiling translate to heterogeneous ad hoc laptops with peer-transfer costs and failures? | Compare profiled adaptive placement to static and reactive baselines |
| Hung et al. (2018), [VideoEdge, SEC](https://www.microsoft.com/en-us/research/publication/videoedge-processing-camera-streams-using-hierarchical-clusters/) | Select video analytics query implementations and hierarchical placement | Our deployment is a small, changing local cluster with transient reachability and explicit handover context | Cost-aware placement and adaptive local profile |
| Jiang et al. (2018), [Chameleon, SIGCOMM](https://www.microsoft.com/en-us/research/wp-content/uploads/2018/05/Chameleon_SIGCOMM2018.pdf) | Adaptive analytics configurations using spatial/temporal correlation | Whether simple hysteresis plus proactive camera context works with commodity devices remains a testable question | Profile policy ablation, accuracy and latency trade-off |
| [Collaborative Intelligent Cross-Camera Video Analytics at Edge (2019)](https://arxiv.org/abs/1909.10468) | Envisions collaborative inference across correlated cameras | Practical integration of collaboration, scheduling and recovery in our small testbed | Camera topology hints + ephemeral IDs + bounded task transfer |
| Jain et al. (2020), [ReXCam](https://web.cs.ucla.edu/~ravi/CS239_W20/papers/rexcam.pdf) | Cross-camera search reduces required processing using spatial and temporal information | Transfer to constrained heterogeneous laptops and failure conditions needs evaluation | Explicit hint confidence, bounded expiry and scheduling ablation |
| Tieu, Dalley & Grimson (2005), [Inference of Non-Overlapping Camera Network Topology](https://people.csail.mit.edu/dalleyg/pubs/iccv05.pdf) | Learns which cameras connect and the travel time between them | Learns the layout. Acting on one person who does not arrive is a separate step | We set routes by hand now and could learn them later |
| Loy, Xiang & Gong (2009), [Time Delayed Probabilistic Graphical Model](https://www2.cs.sfu.ca/~mori/courses/cmpt888/summer10/papers/loy_iccv09.pdf) | Finds unusual activity across cameras that do not overlap | Models overall activity. Does not address laptop failure or load | A simple per-person deadline that also checks the camera was working |
| Xu et al. (2019), [Video Analytics with Zero-streaming Cameras (DIVA)](https://arxiv.org/abs/1904.12342) | Video stays on the camera and is examined only when someone asks | Searches stored video with cloud help | Search small text records across laptops, without the cloud, and name those that did not answer |
| Ongaro & Ousterhout (2014), [Raft, USENIX ATC](https://files.usenix.org/s3fs-public/cdn/atc14-paper-ongaro.pdf) | Replicated state and majority election | Applying consensus to the control plane still requires worker fences and local degradation semantics | Existing consensus service, epoch-based assignments and failover test |

## Research gap in plain words

Each part of our idea exists already: predicting travel between cameras, finding unusual activity, searching video at the edge, and sharing work between machines. **We do not claim to have invented any of them.**

In the papers above we did not find one small system that joins them so that:

1. a predicted arrival is used **twice**, to warn about a missing person and to keep computing room at the next camera,
2. a **broken camera is never mistaken for a missing person**, and
3. it keeps working on ordinary laptops **without the cloud** when the coordinator fails.

This was a short search and not a complete survey, so say "we did not find" and never "the first".

## Hypotheses

**Status on 30 December:** H1 is **not supported so far** for the CPU forecast part. Its error was larger than assuming no change on two short recordings. The handover part of H1 is still to be tested. The others await physical measurements.

- H1: Context-aware predictive policy lowers deadline miss ratio relative to static and reactive placement under matched mixed workloads. Compare full policy with handover hints disabled.
- H2: Local analytics plus compact events reduces transmitted bytes compared with central raw-stream processing at a matched input and evaluated quality.
- H3: Local execution, durable replay and fenced control recovery preserve more event continuity than a control-dependent centralized pipeline under failure.
- H5: Checking that the next camera was working removes the false alerts caused by camera or network failure, compared with a plain timer.
- H4: Adaptation improves throughput or latency under resource pressure at a measurable quality cost; report the Pareto trade-off and adverse results.

These questions define a testable integration-level contribution. Existing literature already covers resource-aware analytics, cross-camera collaboration and distributed consensus individually. We will quantify their combination in a heterogeneous, constrained, self-organizing LAN rather than asserting general superiority.

## Team reading assignments

Sujith: Shi, Satyanarayanan, VideoEdge (architecture and dynamic membership). Bhavith: Chameleon, collaborative cross-camera, ReXCam (detection/tracking, camera coordination). Vignesh: VideoStorm and Chameleon (resource profiling/adaptation, metrics). Harshith: Raft and LF Edge resources (deployment, control availability). Each member records a one-paragraph comparison and one testable implication by Dec 27; all cross-review by Jan 3.
