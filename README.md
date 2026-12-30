# ORBIT-EDGE X

**Phones become safety cameras. Nearby laptops watch the video together, notice when someone does not arrive where expected, and keep working when a laptop or the network fails. No cloud is needed.**

![Live dashboard showing two cameras, two laptops, the Head, a missed arrival and a search](docs/images/live-dashboard.png)

*The dashboard connected to our one-computer demo. The pictures are generated and no real person was filmed.*

## The idea in one minute

A college fest needs temporary cameras. Sending every video to one server is slow, uses a lot of network, and stops completely if that server fails.

We place phones as cameras and let ordinary laptops share the work:

1. **See.** Each laptop finds people and objects in its own phone's video.
2. **Share little.** Only small text records leave the laptop, such as "person, camera 1, 10:42". The video stays.
3. **Predict.** If someone walks out of camera 1 towards camera 2, the system expects them there.
4. **Notice.** If they never appear, it asks a person to check the area between the cameras.
5. **Survive.** If the coordinator stops, laptops keep watching and send their records later.

> **Example.** Asha walks past Phone 1 towards the stairs. Phone 2 is at the top. She normally takes 5 seconds. She falls on the stairs, where there is no camera. After the waiting time, the dashboard shows "Expected arrival missed" and a volunteer goes to look.

## Try it on one computer

Python 3.11 or newer is needed. No phone or camera is required.

```sh
git clone https://github.com/ysujith728/orbit-edge-x
cd orbit-edge-x
python -m pip install -r requirements-dev.txt
python -m orbit_edge.live demo
```

The demo takes about 20 seconds. It runs a Head and two laptop programs, shows one person arriving and one going missing, answers a question and rehearses a laptop failure.

To watch it on the dashboard, use two terminals. Node.js 22.12 or newer is needed.

```sh
python -m orbit_edge.live demo --port 8765 --hold
```

```sh
cd dashboard
npm ci
npm run dev
```

Open http://127.0.0.1:5173 and choose **Live API**. For real phones and several laptops, follow the [setup guide](docs/SETUP.md).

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
| Missing arrival alert, search, what-if rehearsal, live map | Working and tested with generated pictures |
| Real object detection (YOLO11n) | Tested on still pictures sent as live video |
| Recovery after the coordinator stops | Tested for 35 seconds on one computer, nothing lost |
| Physical phones, and this full system on two laptops | **To be done by 4 January** |
| Moving a camera to another laptop, matching people across cameras, choosing a new Head | Planned after Review 1 |

## Team

Sujith, Bhavith, Vignesh and Harshith. Ownership is listed in the [task board](implementation-plan/task-board.md).
