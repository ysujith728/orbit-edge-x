# 3. Services and performance metrics

## Services needed for the problem

| Problem to solve | Service | Module |
|---|---|---|
| Get continuous video from temporary cameras | Phone camera service | CORE-13 |
| Find and follow people near the camera | Detection and tracking service | CORE-02, CORE-06 |
| Know where someone should appear next | Handover prediction service | CORE-05 |
| Notice that they did not appear | Missing arrival service | CORE-14 |
| Find a person or object afterwards | Edge search service | CORE-15 |
| Share limited computing power | Monitoring and scheduling services | CORE-03, CORE-07 |
| Prepare for a failure | Rehearsal service | CORE-16 |
| Save power and be ready in time | Camera pacing service | CORE-17 |
| Know whether alerts can be trusted | Alert review and report service | CORE-18 |
| Keep records during a failure | Membership and offline storage services | CORE-01, CORE-08 |
| Move messages | Transport service, HTTP and NanoMQ | CORE-04 |
| Show it to the operator | Live map service | CORE-09 |

## Metrics

**(i) Does it solve the problem?**

| Metric | How it is calculated | Target | Status |
|---|---|---|---|
| Missing arrivals detected (recall) | real alerts / (real alerts + missed cases) | 90% in a supervised trial | Pending physical walks |
| Alerts that were right (precision) | real alerts / (real alerts + false alarms) | 90% | Pending physical walks |
| Alert delay | alert time minus the deadline | Below 2 s | Pending |
| Monitoring downtime | seconds with no working analysis of a camera | Report per failure type | Pending |
| Records lost during a 30 s outage | generated minus received | 0 | **0 lost in a 35 s test, one computer** |

**(ii) Does each service perform well?**

| Service | Metric | Status |
|---|---|---|
| Detection | Precision, recall, milliseconds per picture | Speed measured. Accuracy pending labelled clips |
| Tracking | Identity switches | 0 in 8 transitions, synthetic crossing test |
| Handover | Correct next camera / journeys | 4 of 5, synthetic. The fifth had no route and was correctly refused |
| Search | Correct matches, answer time, bytes returned | Bytes measured. Colour names right for 45 of 64 people |
| Scheduling | Forecast error, decision time, deadline misses | Synthetic decisions tested. Real load pending |
| Transport | Delivery ratio, median and p95 acknowledgement time | **Measured for HTTP and NanoMQ** |
| Membership | Time to notice a lost laptop | Limit is 6 s. Physical timing pending |

**(iii) How does the whole system perform?**

| Metric | How it is measured | Status |
|---|---|---|
| End-to-end delay | Picture captured until the record reaches the Head | **13 ms, 95% within 34 ms, one computer, generated pictures.** Two laptops pending |
| Throughput | Pictures analysed per second across all laptops | Pending |
| CPU and memory use | CORE-03 samples every 2 s | Available live |
| Network use | Bytes on the network interface, with and without video | 38 and 711 KB/s between containers. Two laptops pending |
| Compute cost and energy | CPU seconds per run. Measure joules separately if available | **About 70% less CPU time on a quiet scene**, one laptop, real detector. Energy unavailable |
| Wake request lead | Arrival time minus the time the Head first served the wake hint | **1.9 s**, generated walkers. Actual worker acceleration needs a separate observation |
| Route coverage | Routes with both ends verified / configured routes | Live dashboard. No routes means unavailable. Coverage cannot establish detection accuracy |
| Head payload rate | 8 × counted track and stream body bytes / elapsed seconds | Results scenario. Excludes phone video, control overhead and other traffic |

The Results page and `python -m orbit_edge.live report` summarize the current run. Use independent ground truth and [paired measurements](field-guide.md) for accuracy and traffic. Save the report before a Head restart. Delay statistics exclude delayed records classified as replays.

Targets are our starting goals and may be revised after the pilot. Definitions and the comparison method are in the [evaluation protocol](../research/evaluation.md).
