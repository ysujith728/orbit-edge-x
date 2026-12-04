# Academic Literature Catalogue

This catalogue compiles verified, peer-reviewed research papers and foundational preprints informing the design, implementation, and evaluation of **ORBIT-EDGE X**. Every entry lists verified bibliographic metadata, official DOIs or repository links, core technical contributions, and the specific ORBIT-EDGE X module or research objective it supports.

---

## 1. Edge Computing Architecture and Hierarchical Edge Systems

### 1.1 Edge Computing: Vision and Challenges
- **Authors:** Weisong Shi, Jie Cao, Quan Zhang, Youhuizi Li, and Lanyu Xu
- **Year:** 2016
- **Venue:** *IEEE Internet of Things Journal*, vol. 3, no. 5, pp. 637–646
- **DOI:** [10.1109/JIOT.2016.2579198](https://doi.org/10.1109/JIOT.2016.2579198)
- **Contribution:** Defines the foundational edge computing paradigm—computing at the proximity of data sources to reduce backhaul bandwidth, latency, and privacy exposure, while identifying programmability, naming, data abstraction, and reliability challenges.
- **Relevance to ORBIT-EDGE X:** Establishes the architectural rationale for keeping video decoding and inference on local Worker laptops rather than streaming raw video to a central server.
- **Supports:** Overall Architecture, Research Objectives 1 & 9.

### 1.2 The Emergence of Edge Computing
- **Author:** Mahadev Satyanarayanan
- **Year:** 2017
- **Venue:** *Computer* (IEEE Computer Society), vol. 50, no. 1, pp. 30–39
- **DOI:** [10.1109/MC.2017.9](https://doi.org/10.1109/MC.2017.9)
- **Contribution:** Synthesizes cloudlet-based hierarchical offloading, demonstrating how compute placed one wireless hop from data sources achieves low latency, bandwidth savings, and resilience when cloud connectivity degrades.
- **Relevance to ORBIT-EDGE X:** Motivates the multi-tier Head/Worker laptop topology and local survivability during control-plane disconnections.
- **Supports:** Hierarchical Edge Cluster Management (Module 4.1), Connectivity-Aware Synchronization (Module 4.9).

### 1.3 Mobile Fog: A Programming Model for Large-Scale Applications on the Internet of Things
- **Authors:** Kirak Hong, Beate Ottenwälder, Dave Lillethun, Boris Koldehofe, and Umakishore Ramachandran
- **Year:** 2013
- **Venue:** *Proceedings of the Second ACM SIGCOMM Workshop on Mobile Cloud Computing (MCC '13)*, pp. 15–20
- **DOI:** [10.1145/2491266.2491270](https://doi.org/10.1145/2491266.2491270)
- **Contribution:** Introduces a hierarchical, event-driven programming model spanning edge devices and parent orchestrators, supporting spatial aggregation and dynamic scaling across distributed nodes.
- **Relevance to ORBIT-EDGE X:** Directly informs the hierarchical division between Worker Nodes (local sensing/analytics) and the Head Node (regional state aggregation and coordination).
- **Supports:** Hierarchical Edge Cluster Management (Module 4.1), Global Identity Management (Module 4.5).

### 1.4 Fog Computing and Its Role in the Internet of Things
- **Authors:** Flavio Bonomi, Rodolfo Milito, Jiang Zhu, and Sateesh Addepalli
- **Year:** 2012
- **Venue:** *Proceedings of the First Edition of the MCC Workshop on Mobile Cloud Computing (MCC '12)*, pp. 13–16
- **DOI:** [10.1145/2342509.2342513](https://doi.org/10.1145/2342509.2342513)
- **Contribution:** Formalizes multi-tier geo-distributed computing hierarchies emphasizing low latency, location awareness, and real-time analytics across heterogeneous devices.
- **Relevance to ORBIT-EDGE X:** Frames the multi-tier separation between latency-critical local inference and cluster-wide analytics.
- **Supports:** System Architecture, Research Objective 1.

---

## 2. Edge Resource Orchestration and Task Scheduling

### 2.1 Resource Scheduling in Edge Computing: A Survey
- **Authors:** Quyuan Luo, Shihong Hu, Changle Li, Guanghui Li, and Weisong Shi
- **Year:** 2021
- **Venue:** *IEEE Communications Surveys & Tutorials*, vol. 23, no. 4, pp. 2131–2165
- **DOI:** [10.1109/COMST.2021.3106401](https://doi.org/10.1109/COMST.2021.3106401) | **arXiv:** [arXiv:2108.08059](https://arxiv.org/abs/2108.08059)
- **Contribution:** Systematically categorizes edge resource scheduling into computation offloading, joint compute/communication resource allocation, and dynamic provisioning across centralized and distributed control planes.
- **Relevance to ORBIT-EDGE X:** Provides the taxonomy and optimization formulation for jointly weighing laptop compute capacity, queue depth, and Wi-Fi/LAN transfer costs in ORBIT-EDGE X's scheduler.
- **Supports:** Intelligent Task Scheduling (Module 4.3), Research Objectives 2 & 3.

### 2.2 A Survey on Mobile Edge Computing: The Communication Perspective
- **Authors:** Yuyi Mao, Changsheng You, Jun Zhang, Kaibin Huang, and Khaled B. Letaief *(also widely referenced alongside MEC communication-computation literature; verify exact author indexing in IEEE Xplore)*
- **Year:** 2017
- **Venue:** *IEEE Communications Surveys & Tutorials*, vol. 19, no. 4, pp. 2322–2358
- **DOI:** [10.1109/COMST.2017.2745201](https://doi.org/10.1109/COMST.2017.2745201)
- **Contribution:** Models the fundamental trade-offs between local execution latency, wireless transmission energy/delay, and joint radio-computational resource allocation.
- **Relevance to ORBIT-EDGE X:** Guides cost modeling for deciding when a Worker should process frames locally (or degrade quality) versus offloading frames/crops across a constrained wireless LAN.
- **Supports:** Intelligent Task Scheduling (Module 4.3), Research Objective 3.

*(Note: Author list for DOI `10.1109/COMST.2017.2745201` should be checked directly on IEEE Xplore before formal citation in a manuscript, as secondary summaries occasionally merge co-authors from related MEC surveys.)*

---

## 3. Resource Prediction and Intelligent Workload Allocation

### 3.1 Resource Central: Understanding and Predicting Workloads for Improved Resource Management in Large Cloud Platforms
- **Authors:** Eli Cortez, Anand Bonde, Alexandre Muzio, Mark Russinovich, Marcus Fontoura, and Ricardo Bianchini
- **Year:** 2017
- **Venue:** *Proceedings of the 26th Symposium on Operating Systems Principles (SOSP '17)*, pp. 153–167
- **DOI:** [10.1145/3132747.3132772](https://doi.org/10.1145/3132747.3132772)
- **Contribution:** Demonstrates how lightweight supervised ML models trained on historical telemetry (CPU, memory, arrival patterns) accurately predict short-term resource pressure to inform oversubscription and scheduling decisions.
- **Relevance to ORBIT-EDGE X:** Directly justifies ORBIT-EDGE X's phased design—starting with fast `scikit-learn` / tree-based telemetry predictors rather than heavy deep RL for short-horizon worker load forecasting.
- **Supports:** Predictive Resource Intelligence (Module 4.2), Research Objective 2.

### 3.2 CPU Workload Forecasting of Machines in Data Centers Using LSTM Recurrent Neural Networks and ARIMA Models
- **Authors:** Deepak Janardhanan and Enda Barrett
- **Year:** 2017
- **Venue:** *2017 12th International Conference for Internet Technology and Secured Transactions (ICITST)*
- **DOI:** [10.23919/ICITST.2017.8356346](https://doi.org/10.23919/ICITST.2017.8356346)
- **Contribution:** Compares classical time-series ARIMA forecasting against non-linear sequence models (LSTM) on real CPU utilization traces, highlighting non-linear burst handling.
- **Relevance to ORBIT-EDGE X:** Establishes baseline forecasting benchmarks (RMSE/MAPE) when evaluating whether non-linear predictors outperform simple moving-average/ARIMA baselines under bursty video workloads.
- **Supports:** Predictive Resource Intelligence (Module 4.2), Experiment 5.

### 3.3 In-Edge AI: Intelligentizing Mobile Edge Computing, Caching and Communication by Federated Learning
- **Authors:** Xiaofei Wang, Yiwen Han, Chenyang Wang, Qiyang Zhao, Xu Chen, and Min Chen
- **Year:** 2019
- **Venue:** *IEEE Network*, vol. 33, no. 5, pp. 156–165
- **DOI:** [10.1109/MNET.2019.1800286](https://doi.org/10.1109/MNET.2019.1800286)
- **Contribution:** Examines distributed learning across edge nodes for adaptive resource management and caching without centralizing all raw data.
- **Relevance to ORBIT-EDGE X:** Provides long-term research context for decentralized/adaptive intelligence across Workers when scaling beyond single-Head centralized training.
- **Supports:** Predictive Resource Intelligence (Module 4.2), Experimental extensions.

---

## 4. Distributed Video Analytics

### 4.1 Live Video Analytics at Scale with Approximation and Delay-Tolerance (VideoStorm)
- **Authors:** Haoyu Zhang, Ganesh Ananthanarayanan, Peter Bodik, Matthai Philipose, Paramvir Bahl, and Michael J. Freedman
- **Year:** 2017
- **Venue:** *14th USENIX Symposium on Networked Systems Design and Implementation (NSDI '17)*, pp. 377–392
- **Official URL:** [usenix.org/conference/nsdi17/technical-sessions/presentation/zhang](https://www.usenix.org/conference/nsdi17/technical-sessions/presentation/zhang)
- **Contribution:** Profiles multi-knob video query configurations (resolution, frame rate, model size) to expose quality-vs-resource Pareto frontiers and schedules queries according to lag tolerance and accuracy targets.
- **Relevance to ORBIT-EDGE X:** Core blueprint for ORBIT-EDGE X's **quality-aware resource scheduling** and **adaptive inference** knobs on heterogeneous laptops.
- **Supports:** Intelligent Task Scheduling (Module 4.3), Adaptive Inference (Module 4.6), Research Objective 5.

### 4.2 Chameleon: Scalable Adaptation of Video Analytics
- **Authors:** Junchen Jiang, Ganesh Ananthanarayanan, Peter Bodík, Siddhartha Sen, and Ion Stoica
- **Year:** 2018
- **Venue:** *Proceedings of the 2018 Conference of the ACM Special Interest Group on Data Communication (SIGCOMM '18)*, pp. 253–266
- **DOI:** [10.1145/3230543.3230558](https://doi.org/10.1145/3230543.3230558)
- **Contribution:** Exploits temporal and spatial correlation across camera streams to periodically re-profile and select cost-effective video pipeline configurations without exhaustive re-profiling overhead.
- **Relevance to ORBIT-EDGE X:** Informs periodic configuration re-selection across Worker cameras so adaptation overhead stays negligible compared to inference time.
- **Supports:** Adaptive Inference (Module 4.6), Research Objective 5.

### 4.3 Spatula: Efficient Cross-Camera Video Analytics on Large Camera Networks
- **Authors:** Samvit Jain, Xun Zhang, Yuhao Zhou, Ganesh Ananthanarayanan, Junchen Jiang, Yuanchao Shu, Paramvir Bahl, and Joseph Gonzalez
- **Year:** 2020
- **Venue:** *2020 IEEE/ACM Symposium on Edge Computing (SEC 2020)*, pp. 110–124
- **DOI:** [10.1109/SEC50012.2020.00016](https://doi.org/10.1109/SEC50012.2020.00016)
- **Contribution:** Leverages spatial and temporal cross-camera correlations (camera topology and transition delays) to prune candidate search spaces and minimize cross-camera communication and compute costs.
- **Relevance to ORBIT-EDGE X:** Directly inspires ORBIT-EDGE X's **Collaborative Tracking & Global Identity Management**: workers only query or match against spatially/temporally plausible neighbor cameras rather than broadcasting all embeddings cluster-wide.
- **Supports:** Collaborative Tracking (Module 4.5), Research Objective 4.

---

## 5. Multi-Object Tracking (Single-Camera)

### 5.1 Simple Online and Realtime Tracking with a Deep Association Metric (DeepSORT)
- **Authors:** Nicolai Wojke, Alex Bewley, and Dietrich Paulus
- **Year:** 2017
- **Venue:** *2017 IEEE International Conference on Image Processing (ICIP)*, pp. 3645–3649
- **DOI:** [10.1109/ICIP.2017.8296962](https://doi.org/10.1109/ICIP.2017.8296962)
- **Contribution:** Combines Kalman filtering and Hungarian matching with deep appearance descriptors to reduce identity switches during occlusions.
- **Relevance to ORBIT-EDGE X:** Establishes the classic appearance-plus-motion tracking paradigm and illustrates the CPU cost of running Re-ID on every detection vs selective extraction.
- **Supports:** Adaptive Multi-Camera Analytics (Module 4.4).

### 5.2 ByteTrack: Multi-Object Tracking by Associating Every Detection Box
- **Authors:** Yifu Zhang, Peize Sun, Yi Jiang, Dongdong Yu, Fucheng Weng, Zehuan Yuan, Ping Luo, Wenyu Liu, and Xinggang Wang
- **Year:** 2022
- **Venue:** *European Conference on Computer Vision (ECCV 2022)*
- **arXiv:** [arXiv:2110.06864](https://arxiv.org/abs/2110.06864) | **DOI:** [10.48550/arXiv.2110.06864](https://doi.org/10.48550/arXiv.2110.06864)
- **Contribution:** Recovers occluded objects by associating low-confidence detection boxes in a second matching stage without requiring expensive per-frame Re-ID embeddings.
- **Relevance to ORBIT-EDGE X:** Selected as the **Core local single-camera tracker** on Worker laptops due to high accuracy and minimal CPU overhead.
- **Supports:** Adaptive Multi-Camera Analytics (Module 4.4), Research Objective 4.

### 5.3 StrongSORT: Make DeepSORT Great Again
- **Authors:** Yunhao Du, Zhicheng Zhao, Yang Song, Yanyun Zhao, Fei Su, Tao Gong, and Hongying Meng
- **Year:** 2023
- **Venue:** *IEEE Transactions on Multimedia*
- **DOI:** [10.1109/TMM.2023.3240881](https://doi.org/10.1109/TMM.2023.3240881) | **arXiv:** [arXiv:2202.13514](https://arxiv.org/abs/2202.13514)
- **Contribution:** Upgrades DeepSORT with stronger appearance embeddings, NSA Kalman filtering, exponential moving-average feature updates, and lightweight trajectory post-processing (AFLink, GSI).
- **Relevance to ORBIT-EDGE X:** Provides an **EMA appearance-feature aggregation strategy** so Workers can represent an entire tracklet with one compact averaged embedding rather than transmitting per-frame feature vectors.
- **Supports:** Adaptive Multi-Camera Analytics (Module 4.4), Collaborative Tracking (Module 4.5).

### 5.4 BoT-SORT: Robust Associations Multi-Pedestrian Tracking
- **Authors:** Nir Aharon, Roy Orfaig, and Ben-Zion Bobrovsky
- **Year:** 2022
- **Venue:** *arXiv preprint*
- **arXiv:** [arXiv:2206.14651](https://arxiv.org/abs/2206.14651) | **DOI:** [10.48550/arXiv.2206.14651](https://doi.org/10.48550/arXiv.2206.14651)
- **Contribution:** Combines motion, camera-motion compensation, and IoU/Re-ID fusion for robust tracking.
- **Relevance to ORBIT-EDGE X:** Candidate upgrade over ByteTrack when camera jitter or dense crowd occlusions degrade pure IoU association.
- **Supports:** Adaptive Multi-Camera Analytics (Module 4.4).

### 5.5 HOTA: A Higher Order Metric for Evaluating Multi-Object Tracking
- **Authors:** Jonathon Luiten, Aljoša Ošep, Patrick Dendorfer, Philip H. S. Torr, Andreas Geiger, Laura Leal-Taixé, and Bastian Leibe
- **Year:** 2020/2021
- **Venue:** *International Journal of Computer Vision (IJCV)*
- **DOI:** [10.1007/s11263-020-01375-2](https://doi.org/10.1007/s11263-020-01375-2) | **arXiv:** [arXiv:2009.07736](https://arxiv.org/abs/2009.07736)
- **Contribution:** Introduces HOTA, decomposing tracking evaluation into Detection Accuracy (`DetA`) and Association Accuracy (`AssA`) across localization thresholds.
- **Relevance to ORBIT-EDGE X:** Primary metric in `TrackEval` for quantifying how adaptive inference (frame-rate/resolution downscaling) impacts detection vs identity association separately.
- **Supports:** Evaluation Plan ([experiments.md](./experiments.md)), Research Objective 5.

---

## 6. Multi-Camera Tracking and Re-Identification

### 6.1 Omni-Scale Feature Learning for Person Re-Identification (OSNet)
- **Authors:** Kaiyang Zhou, Yongxin Yang, Andrea Cavallaro, and Tao Xiang
- **Year:** 2019
- **Venue:** *IEEE/CVF International Conference on Computer Vision (ICCV 2019)*
- **arXiv:** [arXiv:1905.00953](https://arxiv.org/abs/1905.00953) | **DOI:** [10.48550/arXiv.1905.00953](https://doi.org/10.48550/arXiv.1905.00953)
- **Contribution:** Designs an ultra-lightweight CNN (`OSNet`, ~2.2M parameters in standard width) capturing multi-scale discriminative features with depthwise separable convolutions.
- **Relevance to ORBIT-EDGE X:** Ideal Re-ID backbone for CPU-constrained Worker laptops because its low FLOPs allow fast embedding extraction on tracklet keyframes.
- **Supports:** Collaborative Tracking (Module 4.5), Research Objective 4.

### 6.2 Performance Measures and a Data Set for Multi-Target, Multi-Camera Tracking
- **Authors:** Ergys Ristani, Francesco Solera, Roger S. Zou, Rita Cucchiara, and Carlo Tomasi
- **Year:** 2016
- **Venue:** *ECCV 2016 Workshops*, pp. 17–35
- **DOI:** [10.1007/978-3-319-48881-3_2](https://doi.org/10.1007/978-3-319-48881-3_2)
- **Contribution:** Defines **IDF1**, **IDP**, and **IDR** metrics for evaluating global identity preservation across single- and multi-camera tracks.
- **Relevance to ORBIT-EDGE X:** Standard metric for measuring cross-camera identity association accuracy in ORBIT-EDGE X. *(Note: use the IDF1 metric definition from this paper; do **not** use the retracted DukeMTMC dataset introduced alongside it.)*
- **Supports:** Evaluation Plan ([experiments.md](./experiments.md)).

### 6.3 CityFlow: A City-Scale Benchmark for Multi-Target Multi-Camera Vehicle Tracking and Re-Identification
- **Authors:** Zheng Tang, Milind Naphade, Ming-Yu Liu, Xiaodong Yang, Stan Birchfield, Shuo Wang, Ratnesh Kumar, David Anastasiu, and Jenq-Neng Hwang
- **Year:** 2019
- **Venue:** *IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR 2019)*, pp. 8789–8798
- **DOI:** [10.1109/CVPR.2019.00900](https://doi.org/10.1109/CVPR.2019.00900)
- **Contribution:** Introduces CityFlow (later extended to CityFlowV2), providing calibrated multi-camera traffic streams and spatio-temporal MTMCT baselines.
- **Relevance to ORBIT-EDGE X:** Primary multi-camera dataset and reference architecture for combining appearance similarity with camera topology constraints.
- **Supports:** Collaborative Tracking (Module 4.5), Datasets ([datasets.md](./datasets.md)).

### 6.4 MMPTRACK: Large-scale Densely Annotated Multi-camera Multiple People Tracking Benchmark
- **Authors:** Xiaotian Han, Quanzeng You, Chunyu Wang, Zhizheng Zhang, Peng Chu, Houdong Hu, Jiang Wang, and Zicheng Liu
- **Year:** 2021 (arXiv) / 2023 (WACV)
- **Venue:** *arXiv* / *IEEE/CVF Winter Conference on Applications of Computer Vision (WACV)*
- **arXiv:** [arXiv:2111.15157](https://arxiv.org/abs/2111.15157) | **DOI:** [10.48550/arXiv.2111.15157](https://doi.org/10.48550/arXiv.2111.15157)
- **Contribution:** Provides densely annotated multi-camera indoor person tracking across 5 environments with consented participants and full camera calibration.
- **Relevance to ORBIT-EDGE X:** Ethically sound multi-camera people-tracking benchmark for evaluating Worker collaboration and cross-view Re-ID.
- **Supports:** Datasets ([datasets.md](./datasets.md)), Research Objective 4.

---

## 7. Fault-Tolerant Distributed Systems

### 7.1 In Search of an Understandable Consensus Algorithm (Raft)
- **Authors:** Diego Ongaro and John Ousterhout
- **Year:** 2014
- **Venue:** *2014 USENIX Annual Technical Conference (USENIX ATC '14)*, pp. 305–319
- **Official URL:** [usenix.org/conference/atc14/technical-sessions/presentation/ongaro](https://www.usenix.org/conference/atc14/technical-sessions/presentation/ongaro)
- **Contribution:** Decomposes consensus into leader election, log replication, and safety invariants with term-based fencing to prevent split-brain leaders.
- **Relevance to ORBIT-EDGE X:** Architectural basis for standby-Head leader election and replicated cluster state (realized practically via `etcd` in Module 4.10).
- **Supports:** Fault-Tolerant Cluster Management (Module 4.10), Research Objective 7.

### 7.2 Distributed Snapshots: Determining Global States of Distributed Systems
- **Authors:** K. Mani Chandy and Leslie Lamport
- **Year:** 1985
- **Venue:** *ACM Transactions on Computer Systems (TOCS)*, vol. 3, no. 1, pp. 63–75
- **DOI:** [10.1145/214451.214456](https://doi.org/10.1145/214451.214456)
- **Contribution:** Establishes consistent global checkpointing across asynchronous distributed processes communicating over FIFO channels without halting execution.
- **Relevance to ORBIT-EDGE X:** Guides consistent state checkpointing and reconciliation when Workers reconnect or recover task state across the cluster.
- **Supports:** Dynamic Workload Migration (Module 4.7), Connectivity-Aware Synchronization (Module 4.9).

### 7.3 Unreliable Failure Detectors for Reliable Distributed Systems
- **Authors:** Tushar Deepak Chandra and Sam Toueg
- **Year:** 1996
- **Venue:** *Journal of the ACM (JACM)*, vol. 43, no. 2, pp. 225–267
- **DOI:** [10.1145/226643.226647](https://doi.org/10.1145/226643.226647)
- **Contribution:** Formalizes completeness and accuracy properties of heartbeat/timeout failure detectors in asynchronous networks subject to transient delays.
- **Relevance to ORBIT-EDGE X:** Explains why temporary Wi-Fi packet loss can trigger false suspicions—justifying bounded lease timeouts, idempotent task reassignment, and safe local Worker operation until reconnection.
- **Supports:** Hierarchical Cluster Management (Module 4.1), Fault-Tolerant Cluster Management (Module 4.10).

---

## 8. Adaptive Edge Inference

### 8.1 Neurosurgeon: Collaborative Intelligence Between the Cloud and Mobile Edge
- **Authors:** Yiping Kang, Johann Hauswald, Cao Gao, Austin Rovinski, Trevor Mudge, Jason Mars, and Lingjia Tang
- **Year:** 2017
- **Venue:** *ASPLOS '17: Proceedings of the Twenty-Second International Conference on Architectural Support for Programming Languages and Operating Systems*, pp. 615–629
- **DOI:** [10.1145/3037697.3037698](https://doi.org/10.1145/3037697.3037698)
- **Contribution:** Automatically profiles DNN layers to determine optimal layer-partitioning points between a constrained edge device and a stronger peer/server based on compute latency and intermediate activation size.
- **Relevance to ORBIT-EDGE X:** Foundational reference for **Collaborative Model Execution** (Module 4.8)—demonstrating that partitioning only pays off at specific bottleneck layers where intermediate tensor size is smaller than the raw input frame.
- **Supports:** Collaborative Model Execution (Module 4.8), Research Objective 8.

### 8.2 Edge AI: On-Demand Accelerating Deep Neural Network Inference via Edge Computing (Edgent)
- **Authors:** En Li, Liekang Zeng, Zhi Zhou, and Xu Chen
- **Year:** 2020
- **Venue:** *IEEE Transactions on Wireless Communications*, vol. 19, no. 1, pp. 447–457
- **DOI:** [10.1109/TWC.2019.2946140](https://doi.org/10.1109/TWC.2019.2946140)
- **Contribution:** Co-optimizes DNN partitioning and early-exit right-sizing under dynamic wireless bandwidth constraints to meet latency deadlines.
- **Relevance to ORBIT-EDGE X:** Motivates pairing model-size/resolution adaptation with network-aware offloading decisions.
- **Supports:** Adaptive Inference (Module 4.6), Collaborative Model Execution (Module 4.8).

### 8.3 Reducto: On-Camera Filtering for Resource-Efficient Real-Time Video Analytics
- **Authors:** Yuanqi Li, Arthi Padmanabhan, Pengzhan Zhao, Yufei Wang, Guoqing Harry Xu, and Ravi Netravali
- **Year:** 2020
- **Venue:** *Proceedings of the Annual Conference of the ACM Special Interest Group on Data Communication (SIGCOMM '20)*, pp. 359–376
- **DOI:** [10.1145/3387514.3405874](https://doi.org/10.1145/3387514.3405874)
- **Contribution:** Uses lightweight low-level frame differencing on the edge source to drop redundant/static frames before running expensive DNN inference.
- **Relevance to ORBIT-EDGE X:** Practical, CPU-cheap technique for Workers to shed load during static camera intervals without hurting tracking accuracy.
- **Supports:** Adaptive Inference (Module 4.6), Research Objective 5.

### 8.4 Scaling Video Analytics on Constrained Edge Nodes (FilterForward)
- **Authors:** Christopher Canel, Thomas Kim, Giulio Zhou, Conglong Li, Hyeontaek Lim, David G. Andersen, Michael Kaminsky, and Subramanya R. Dulloor
- **Year:** 2019
- **Venue:** *SysML '19 / arXiv*
- **arXiv:** [arXiv:1905.13536](https://arxiv.org/abs/1905.13536) | **DOI:** [10.48550/arXiv.1905.13536](https://doi.org/10.48550/arXiv.1905.13536)
- **Contribution:** Runs ultra-lightweight micro-classifiers on constrained edge nodes to forward only relevant frames/events upstream.
- **Relevance to ORBIT-EDGE X:** Supports selective metadata/crop transmission over congested LAN links rather than continuous raw streaming.
- **Supports:** Adaptive Inference (Module 4.6), Role of Edge Computing.

---

## 9. Distributed Workload Migration and Recovery

### 9.1 Live Service Migration in Mobile Edge Clouds
- **Authors:** Andrew Machen, Shiqiang Wang, Kin K. Leung, Bong Jun Ko, and Theodoros Salonidis
- **Year:** 2018
- **Venue:** *IEEE Wireless Communications*, vol. 25, no. 1, pp. 140–147
- **DOI:** [10.1109/MWC.2017.1700011](https://doi.org/10.1109/MWC.2017.1700011)
- **Contribution:** Designs a layered framework for migrating stateful edge services (base image, application runtime, incremental memory/state) to minimize downtime and bandwidth overhead.
- **Relevance to ORBIT-EDGE X:** Explains why migrating full containers/VMs over Wi-Fi incurs multi-second stalls—supporting ORBIT-EDGE X's choice of **lightweight checkpointed task state migration** (camera offsets + active tracklet state) between pre-warmed Worker laptops.
- **Supports:** Dynamic Workload Migration (Module 4.7), Research Objective 7.

### 9.2 Dynamic Service Migration in Mobile Edge Computing Based on Markov Decision Process
- **Authors:** Shiqiang Wang, Rahul Urgaonkar, Murtaza Zafer, Ting He, Kevin Chan, and Kin K. Leung
- **Year:** 2019
- **Venue:** *IEEE/ACM Transactions on Networking*, vol. 27, no. 3, pp. 1272–1288
- **DOI:** [10.1109/TNET.2019.2916577](https://doi.org/10.1109/TNET.2019.2916577)
- **Contribution:** Formulates when the long-term benefit of migrating an edge task outweighs migration transfer cost and service interruption delay.
- **Relevance to ORBIT-EDGE X:** Provides the theoretical hysteresis/cost-benefit foundation so the Head Node's scheduler does not thrash tasks between Worker laptops under transient CPU spikes.
- **Supports:** Intelligent Task Scheduling (Module 4.3), Dynamic Workload Migration (Module 4.7).

### 9.3 You Can Teach Elephants to Dance: Agile VM Handoff for Edge Computing
- **Authors:** Kiryong Ha, Yoshihisa Abe, Thomas Eiszler, Zhuo Chen, Wenlu Hu, Brandon Amos, Rohit Upadhyaya, Padmanabhan Pillai, and Mahadev Satyanarayanan
- **Year:** 2017
- **Venue:** *Proceedings of the Second ACM/IEEE Symposium on Edge Computing (SEC '17)*, Article 12, pp. 1–14
- **DOI:** [10.1145/3132211.3134453](https://doi.org/10.1145/3132211.3134453)
- **Contribution:** Demonstrates delta-based live state handoff across cloudlets under limited bandwidth, emphasizing incremental state synchronization.
- **Relevance to ORBIT-EDGE X:** Reinforces sending compact state deltas (new/updated tracklets and frame checkpoints) during task migration and post-disconnection recovery.
- **Supports:** Dynamic Workload Migration (Module 4.7), Connectivity-Aware Synchronization (Module 4.9).
