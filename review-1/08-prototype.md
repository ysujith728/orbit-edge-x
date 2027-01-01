# 8. Initial prototype and experiments

Every result says whether its input was real or generated. Nothing here is a claim about accuracy on real scenes.

Use the [field guide](field-guide.md) to reproduce the coverage dashboard, score the paired walk trial and record LAN measurements. Physical rows are blank until observed.

## What the rubric asks and where it is shown

| Requirement | What we show |
|---|---|
| (i) Programs representing the application | `python -m orbit_edge.live demo` runs a Head and two laptops |
| (ii) Getting data from relevant sources | Phone streams, webcams, video files and a generated scene |
| (iii) Sending data to an edge device | Phone video to the laptop, then text records to the Head |
| (iv) Processing functions | Detection, tracking, next-camera prediction, missing arrival, search |
| (v) Demonstration and observations | Live dashboard and the experiments below |

![Watch page with a person on the way to the first floor](../docs/images/watch-expected.png)

*Captured from the running demo with generated pictures.*

## Test computer

Windows 11, Intel Core i7-1355U, 15.7 GB memory, Python 3.13.2, no GPU used. Date: 30 December 2026. All experiments below ran on this **one** computer unless stated.

## Experiment 1. The complete story

Input: generated pictures. Network: real local HTTP.

A red shape walks from phone 1 to phone 2. A blue shape leaves phone 1 and never arrives.

| Check | Result |
|---|---|
| Red arrival recognised | Yes, 1 arrival and no alert |
| Blue raises an alert | Yes, 1 missing alert |
| "blue person last 5 minutes" | 1 correct sighting, 180 bytes returned |
| "What if laptop A fails?" | Phone 1 would move to laptop B |

## Experiment 2. The Head stops for 35 seconds

Input: generated pictures.

| Measurement | Result |
|---|---|
| Pictures still analysed during the outage | 263 |
| Records waiting when the Head returned | 211 |
| Records dropped | 0 |
| Time to reconnect | 2.5 s |
| Time to clear the backlog | 5.3 s |

**Observation.** Edge autonomy works: analysis never depended on the Head.

## Experiment 3. Real object detection

Input: two still photographs sent as 30 FPS video streams. Model: YOLO11n on the CPU.

| Measurement | Result |
|---|---|
| Objects found | 1 bus and 6 people, matching the photographs |
| Time per picture, two streams | About 220 to 260 ms |
| Pictures skipped to stay live | 266 of 291 per stream |
| Answer to "people" | 6 records, 1,089 bytes |

**Observation.** Detection is the slowest step, so skipping to the newest picture is necessary. This experiment also exposed a fault: skipped pictures were treated as lost tracks and one person was stored twice. We fixed it and added a test.

## Experiment 4. HTTP compared with NanoMQ (LF Edge)

Input: 1,000 identical generated records, 3 trials each, order alternated. NanoMQ 0.25.7 in Docker.

| Transport | Delivered | Median acknowledgement | 95th percentile |
|---|---|---|---|
| HTTP | 3,000 of 3,000 | 13.2 to 14.7 ms | 22.9 to 24.2 ms |
| NanoMQ, QoS 1 | 3,000 of 3,000 | 0.8 to 0.9 ms | 1.6 to 1.9 ms |

**Observation.** NanoMQ was much faster here, mainly a comparison of our two adapters: MQTT keeps one connection open, while our HTTP client opens a new one for each record. Network and broker failure trials are pending.

## Experiment 5. Scheduling with a forecast

Input: synthetic worker readings.

| Situation | Before the fix | Now |
|---|---|---|
| Laptop A rising to 95% CPU, laptop B idle | Work stayed on A | Work moves to B |
| A person is heading to laptop B's camera | B attracted extra work | Extra work goes to laptop C |

## Experiment 6. Waking the next camera

**Early wake time.** Input: generated walkers. The camera at phone 2 was woken 1.9 s before the person appeared (middle value of 3 arrivals).

**CPU time.** Input: one quiet still picture sent as live video, real YOLO11n on the CPU, 10 seconds per run, order mixed.

| Mode | Pictures analysed | CPU time |
|---|---|---|
| Fixed, 5 per second | 48, 48 | 60.0 s, 58.9 s |
| Paced, 1 per second when quiet | 9, 11 | 19.0 s, 16.0 s |

**Observation.** A quiet camera used about 70% less CPU time. This is the best case: a busy camera saves nothing, and the default quiet rate of 2 saves less.

## Experiment 7. Is the CPU forecast any good?

Input: real CPU readings from one laptop in normal use, two recordings of 110 seconds. Value: average error, in CPU points, of a forecast 5 seconds ahead.

| Recording | Old forecast | Improved forecast | Assuming no change |
|---|---|---|---|
| First, used while choosing the rule | 12.5 | 9.2 | **8.4** |
| Second, checked only afterwards | 13.7 | 11.4 | **9.4** |

**Observation.** Our dashboard chart showed that the forecast overreacted, so we improved it. It is **still not better than assuming no change**. We therefore do not claim that CPU forecasting helps yet. Predicting a *person's arrival* does work, and that is what wakes the next camera. Follow-up: [issue #69](https://github.com/ysujith728/orbit-edge-x/issues/69).

## Experiment 8. The eleven acceptance checks, run by one command

Input: generated pictures, one computer, real local HTTP. Date: 1 January 2027. Command: `python -m orbit_edge.live rehearse`.

| Check | Observed |
|---|---|
| Joining, wrong token, records, completed walk, stopped walk, camera off, search, report | All passed |
| A stopped laptop is shown as lost | After 5.4 s |
| Head away for 30 s | 222 pictures analysed, 177 records waited, 0 lost, all delivered 3.5 s after it returned |
| Camera 2 woken before the person | 1.9 s |
| Picture of a search result, and Ghost View | Sent by the laptop that owns the camera |

**Observation.** All 11 checks and 2 video checks passed on one computer. They still have to pass with phones and two laptops. `python -m orbit_edge.live field-check` guides the team through the same list.

## Experiment 9. How good is the detector on pictures people have labelled?

Input: 150 COCO val2017 photographs that contain people, chosen at random with seed 20270104. YOLO11n was not trained on them. CPU only, confidence 0.4. Command: `python experiments/detector_check.py --annotations <instances_val2017.json>`.

| People | Found correctly | Wrong boxes | Missed | Precision | Recall |
|---|---|---|---|---|---|
| At least a quarter of the picture height | 219 | 14 | 46 | 94% | 83% |
| All sizes | 331 | 36 | 211 | 90% | 61% |

Middle detection time was 69 ms per picture.

**Observation.** Boxes are usually right, but small and partly hidden people are missed. Place phones so that a walker fills at least a quarter of the picture height. COCO photographs are not phone video of our route, so Bhavith's clip check in [#3](https://github.com/ysujith728/orbit-edge-x/issues/3) is still needed.

## Experiment 10. Real walking people, search and Ghost View

Input: the public OpenCV sample `vtest.avi`, real pedestrians seen from above, played as one camera on one computer with YOLO11n.

| Measurement | Result |
|---|---|
| Records sent, lost, repeated | 1,113, 0, 0 |
| Picture to Head delay, median and p95 | 154 ms and 278 ms |
| Pictures analysed per second, without and with Ghost View open | 4.8 and 4.8 |
| People drawn as figures, middle value per view | 7, all matched to their track |
| Sent per second for the same camera | Ghost 3.2 KB, real video 177 KB |

**Colour names.** The clothing of 77 people in COCO val2017 photographs was labelled by eye with help from an AI assistant before the program's answers were opened. The program named 64 and was right for 45 (70%). It said "unknown" for 13. White in shade, dark blue and striped clothes are the usual mistakes.

**Observation.** Ghost View first drew almost nobody in this video, because distant people were too small. Each tracked person is now enlarged before the model looks. Colour search is a helpful filter, not proof. Ask by object and time first.

**Ghost View on labelled people.** Input: 100 COCO val2017 photographs with 388 labelled people. Dim light was simulated by darkening the photographs and adding noise.

| Light | People at least a quarter of the picture height | Detected | Drawn as a figure |
|---|---|---|---|
| As photographed | 183 | 155 | 144 |
| 35% | 183 | 150 | 139 |
| 15% | 183 | 137 | 122 |

Of 205 smaller people, 77 were detected and 67 drawn in normal light.

## Experiment 11. Real network failures between five isolated computers

Input: the same public pedestrian video, YOLO11n. Two phones, two laptops and the Head each ran in a Docker container with its own network interface, on **one real machine**. Date: 2 January 2027. Command: `python experiments/isolated_trials.py faults`.

| Failure | Observed |
|---|---|
| Wrong join token | The laptop stopped by itself and never appeared |
| Phone 2 cut off the network | Shown after 4.9 s. Its laptop stayed active |
| Someone heading for phone 2 meanwhile | "Could not be checked", 0 false missing alerts |
| Head cut off for 30 s | 237 pictures still analysed, about 1,700 records waited, 0 dropped, 0 repeated. Caught up 35 s after the network returned |
| Laptop 2 killed | Shown after 5.4 s, live again 6.7 s after a restart |

**Observation.** A busy scene needs about as long to catch up as the Head was away. The Head stayed in the same process here. Its restart is covered by Experiment 8.

## Experiment 12. HTTP and NanoMQ between separate computers

Input: identical generated records. Sender, receiver and broker were three containers on one real machine. 3 trials of 1,000 each, order alternated. Command: `python experiments/isolated_trials.py transport`.

| Transport | Delivered | Median acknowledgement | 95th percentile |
|---|---|---|---|
| HTTP | 3,000 of 3,000 | 1.0 to 1.1 ms | 2.3 to 2.6 ms |
| NanoMQ, QoS 1 | 3,000 of 3,000 | 0.3 to 0.7 ms | 0.5 to 1.4 ms |

**Broker restarted during 1,500 records.** Sending paused for 1.0 s and then went on by itself, but **2 records never reached the receiver** although the broker had confirmed them. A first shorter trial lost 3.

**Observation.** NanoMQ is faster, but its confirmation means "the broker has it", not "the Head has it". Our HTTP confirmation comes from the Head, and the laptop keeps the record until then. That is why the live system uses HTTP. Using NanoMQ live would need a persistent session and broker storage.

## Experiment 13. What does analysing at the edge save on the network?

Input: the same public pedestrian video as 10 pictures a second of Motion JPEG, YOLO11n at up to 5 a second. Laptop B has the camera. **Central:** B sends the video to A, and A analyses it. **Edge:** B analyses it and sends records to A. Bytes were read from B's network interface at both ends of a 60 s window. Three pairs, order alternated, after a warm-up. A and B were containers on **one real machine** (Intel Core i7-1355U, Windows 11, Docker 29.5.2). Date: 2 January 2027. Command: `python experiments/isolated_trials.py traffic`.

| Middle value and range | Central | Edge |
|---|---|---|
| Sent by laptop B | 711 KB/s (702 to 713) | 38 KB/s (36 to 38) |
| Pictures analysed in a window | 277 (274 to 278) | 272 (255 to 273) |
| CPU seconds on A | 262 (261 to 273) | 4 (4 to 5) |
| CPU seconds on B | 0.5 (0.4 to 1.4) | 267 (267 to 271) |
| Median picture to Head delay, per window | 205 to 231 ms | 225 to 237 ms |
| 95th percentile of that delay, per window | 0.5 to 2.2 s | 2.1 to 2.2 s |

**Observation.** The edge design sent about 19 times less, 95% in this scene, for nearly the same pictures. It does not save computing. It moves it to the laptop with the camera. The saving is smaller than the payload comparison on Results suggests, because this counts every network byte, including connections and headers. A quieter scene or more efficient video such as H.264 would change the ratio. Both designs were similarly slow in the worst 5%, since everything shared one processor.

## Earlier measurements

- **Resource monitoring, real laptop (Vignesh, i7-12700H).** CPU rose from 5.4% to 26.8% under 8 load processes, and the headroom score fell from 0.660 to 0.530. [Details](../docs/progress/module-1/vignesh.md).
- **Two physical laptops over a phone hotspot (Vignesh and Sujith, 21 December).** Work went to the free laptop, moved when it was stopped, and returned when it came back. Synthetic pictures, real resource readings. [Details](../requirements/integration/int-02-cluster-scheduling-ui/BUILD-NOTES.md).

## Still to do before Review 1

| Item | Owner | Due |
|---|---|---|
| Run the [setup guide](../docs/SETUP.md) with two phones and two laptops, then `python -m orbit_edge.live field-check` on the Head's laptop | All, led by Sujith | 4 January |
| 20 labelled walks, each alert reviewed on the dashboard | Sujith runs, Bhavith labels | 4 January |
| Save `python -m orbit_edge.live report` after each run | Sujith | 4 January |
| Unplug a laptop during the run and time the map change | Harshith | 4 January |
| Measure network bytes with and without video | Vignesh | 4 January |

## Live demonstration, about 5 minutes

1. On **Watch**, show "All clear".
2. A teammate walks from phone 1 to phone 2. Point out the moving dot, and phone 2 waking early.
3. They stop before phone 2. Read the headline aloud when it changes. Press **Really did not arrive**.
4. Ask `person last 5 minutes`.
5. On **System**, choose **What if this laptop fails?**, then stop that laptop for real. Its camera will not move yet, so say that this is INT-04.
6. Restart the laptop and show it return.
7. On **Results**, show the score and the delays.

**Backup.** If Wi-Fi or a phone fails, run `python -m orbit_edge.live demo --open` and say that the pictures are generated.
