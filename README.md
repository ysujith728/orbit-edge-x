# ORBIT-EDGE X

**Can a campus volunteer tell the difference between a missed arrival and a camera going offline?** ORBIT-EDGE X uses nearby laptops to analyse phone video, predict the next camera and flag a route for a human check. It runs on a private network without a cloud server.

![Watch showing two verified feeds and a missed arrival at the main stairs](docs/images/edge-watch.png)

*Generated walkers on one computer, two worker processes, real local HTTP. The [Review 1 field guide](review-1/field-guide.md) includes the three-minute demo, physical test protocol and team assignments.*

This is a supervised college prototype. It cannot establish identity or diagnose an emergency. If the Head stops, connected workers keep analysing their own inputs and queue records. If a worker stops, its cameras lose analysis until it returns. Automatic reassignment is planned.

## The idea in one minute

A college fest needs temporary cameras. Sending every video to one server is slow, uses a lot of network, and stops completely if that server fails.

We place phones as cameras and let ordinary laptops share the work:

1. **See.** Each laptop finds people and objects in its own phone's video.
2. **Share little.** Only small text records leave the laptop all the time, such as "person, camera 1, 10:42". Video stays there and is sent only when someone opens a clip or a live view.
3. **Predict.** If someone walks out of camera 1 towards camera 2, the system expects them there.
4. **Notice.** If they never appear, it asks a person to check the area between the cameras.
5. **Prepare.** Quiet cameras run slowly to save power, and the next one wakes up before the person arrives.
6. **Survive.** If the coordinator stops, laptops keep watching and send their records later.

> **Example.** A walker leaves the ground floor. If the first-floor camera stays online but sees no arrival in time, Watch asks a volunteer to check the stairs. If that camera lost Wi-Fi, the arrival cannot be verified. Check the feed before drawing conclusions.

## Try it on one computer

Python 3.11 or newer is needed. No phone or camera is required.

```sh
git clone https://github.com/ysujith728/orbit-edge-x
cd orbit-edge-x
python -m pip install -r requirements-dev.txt
python -m orbit_edge.live demo
```

The demo takes about 20 seconds. It runs a Head and two laptop programs, shows one person arriving and one going missing, answers a question and rehearses a laptop failure.

To see it in the control room, build the dashboard once (Node.js 22.12 or newer) and open it:

```sh
cd dashboard
npm ci
npm run build
cd ..
python -m orbit_edge.live demo --open
```

Your browser opens by itself. The story repeats every 16 seconds. Press Ctrl+C to stop. For real phones and several laptops, follow the [setup guide](docs/SETUP.md).

## Three things to try

1. **Find the break.** Select Sample, two laptops and Camera outage. Watch shows one verified feed, two workers and zero routes with both feeds. Select the affected path to inspect its worker.
2. **Keep the video local.** In Live, ask `blue person last 5 minutes` during the generated demo. The answer reports which laptops replied and the size of the returned metadata.
3. **Challenge the comparison.** On Results change the assumed video bitrate. The [traffic model](review-1/field-guide.md#experiment-b--what-work-moved-to-the-edge) compares video with counted HTTP payloads. Actual LAN traffic requires the paired experiment.

## Where to go next

| I want to | Read |
|---|---|
| Understand the whole project | [Project guide](docs/GUIDE.md) |
| Connect phones and laptops | [Setup guide](docs/SETUP.md) |
| See how each edge computing idea is used | [Edge concepts](docs/GUIDE.md#how-we-use-edge-computing) |
| Prepare for Review 1 | [Review 1 package](review-1/README.md) |
| Check what is finished | [Task board](implementation-plan/task-board.md) |
| Study the design | [Architecture](architecture/README.md) and [message formats](architecture/contracts.md) |
| Read exact requirements | [Requirements](requirements/SOR.md) and [module specifications](requirements/README.md) |
| See related research | [Literature survey](research/literature.md) |
| Contribute | [Contributing](CONTRIBUTING.md) |

## What works today

| Part | Status on 30 December 2026 |
|---|---|
| Joining, health checks, resource measurement, scheduling, tracking, arrival prediction | Working and tested |
| Missing arrival alert, what-if rehearsal, control room, alert reviews | Working and tested with generated pictures. All 11 acceptance checks pass on one computer |
| Search with pictures, clips, live video and Ghost View | Working. Tested with generated pictures and one public video of real pedestrians |
| Pacing and wake requests | 1.9 s median request lead on generated arrivals. About 70% less CPU time in a quiet-scene pilot with real YOLO |
| CPU forecasting | Higher error than assuming no change on two traces. [Follow-up](https://github.com/ysujith728/orbit-edge-x/issues/69) |
| Real object detection (YOLO11n) | On 150 labelled photographs: 94% of boxes right and 83% of people found when they fill a quarter of the picture height |
| Network use, measured between two isolated containers | Edge analysis sent 38 KB/s where central video needed 711 KB/s, about 95% less |
| Recovery after the coordinator stops | Tested for 35 seconds on one computer, and with a real 30 second network cut between containers. Nothing lost |
| Physical phones, and this full system on two laptops | **To be done by 4 January** |
| Moving a camera to another laptop, matching people across cameras, choosing a new Head | Planned after Review 1 |

## Team

Sujith, Bhavith, Vignesh and Harshith. Ownership is listed in the [task board](implementation-plan/task-board.md).
