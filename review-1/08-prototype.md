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

## Earlier measurements

- **Resource monitoring, real laptop (Vignesh, i7-12700H).** CPU rose from 5.4% to 26.8% under 8 load processes, and the headroom score fell from 0.660 to 0.530. [Details](../docs/progress/module-1/vignesh.md).
- **Two physical laptops over a phone hotspot (Vignesh and Sujith, 21 December).** Work went to the free laptop, moved when it was stopped, and returned when it came back. Synthetic pictures, real resource readings. [Details](../requirements/integration/int-02-cluster-scheduling-ui/BUILD-NOTES.md).

## Still to do before Review 1

| Item | Owner | Due |
|---|---|---|
| Run the [setup guide](../docs/SETUP.md) with two phones and two laptops, and record FPS and delay | All, led by Sujith | 4 January |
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
