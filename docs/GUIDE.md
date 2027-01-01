# Project guide

This guide explains ORBIT-EDGE X from the beginning. You do not need to know edge computing first.

- [The problem](#the-problem)
- [Our solution](#our-solution)
- [Words used in this project](#words-used-in-this-project)
- [A complete example](#a-complete-example)
- [Use cases](#use-cases)
- [Features](#features)
- [How we use edge computing](#how-we-use-edge-computing)
- [What each module does](#what-each-module-does)
- [The dashboard](#the-dashboard)
- [Limits](#limits)
- [Questions a reviewer may ask](#questions-a-reviewer-may-ask)

## The problem

Places such as a college fest, a lab or a car park often need several cameras for a short time. There are two usual ways to handle the video, and both have a weakness.

| Usual way | What goes wrong |
|---|---|
| Send all video to one server or the cloud | Heavy network use, slower response, video leaves the site, and everything stops if the server or internet fails |
| Let each camera computer work alone | A slow laptop struggles while a fast one is idle, and nobody notices what happens *between* cameras |

## Our solution

Laptops near the cameras do the work and cooperate.

```mermaid
flowchart LR
    P1[Phone 1] -->|video| A[Laptop A<br/>finds and tracks people]
    P2[Phone 2] -->|video| B[Laptop B<br/>finds and tracks people]
    A -->|small text records| H[Head<br/>coordinates]
    B -->|small text records| H
    H --> D[Dashboard<br/>map, alerts, search]
    D -.->|question| H
    H -.->|same question| A
    H -.->|same question| B
```

Video travels only from a phone to its own laptop. Everything after that is short text.

## Words used in this project

| Word | Simple meaning |
|---|---|
| **Edge computing** | Processing data close to where it is created instead of in a distant data centre |
| **Edge node** or **worker** | A laptop that reads cameras and analyses them |
| **Head** | The program that coordinates the laptops. It can run on one of the same laptops |
| **Metadata** | A short text record about a picture, such as "person, camera 1, 10:42", not the picture itself |
| **Detection** | Finding objects in a picture. We use a small AI model called YOLO |
| **Tracking** | Recognising that the person in this picture is the same one as in the previous picture |
| **Handover** | Someone leaving one camera's view and heading to another |
| **Heartbeat** | A message every 2 seconds that means "I am still working" |
| **Offloading** | Giving some work to another laptop |
| **Outbox** | A small file on each laptop that keeps records until the Head confirms them |
| **Quorum** | More than half of the voters agreeing, for example 2 of 3 |

## A complete example

**Setting:** a college fest with no reliable internet. Phone 1 watches the ground floor and Phone 2 the first floor. The stairs between them have no camera.

| Time | What happens | Part of the system |
|---|---|---|
| 10:00 | Both laptops join with a shared secret token and appear on the map | Joining (CORE-01) |
| 10:42:00 | Laptop A sees a person on Phone 1 and starts a track | Detection and tracking (CORE-02, 06, 13) |
| 10:42:04 | The person leaves the picture on the right, towards the stairs | Handover prediction (CORE-05) |
| 10:42:04 | The site map shows a dot moving along "Main stairs": "Person due in 5 s" | Control room (CORE-09) |
| 10:42:05 | Phone 2, which was running slowly to save power, wakes up before they arrive | Wake the next camera (CORE-17) |
| 10:42:16 | Nobody has appeared on Phone 2. The screen says "Someone did not arrive. Check Main stairs." | Missing arrival (CORE-14) |
| 10:43 | A volunteer finds them resting and presses "Really did not arrive" | Alert review (CORE-18) |
| 10:44 | The operator asks "blue person last 5 minutes" and sees the last sighting | Search (CORE-15) |
| 10:50 | The Head's laptop restarts. Laptops A and B keep watching and save their records | Outbox (CORE-08) |
| 10:51 | The Head returns and receives the saved records | Outbox (CORE-08) |

The times are an illustration. Real waiting times are set for each pair of cameras.

## Use cases

**1. College fest or event safety (our main use case).**
Example: a visitor walks towards the basement stairs and does not come out at the other end. A volunteer is asked to check. Phones make temporary cameras, and it works without internet.

**2. Lost property.**
Example: "Where is my red backpack?" The operator types `red backpack last 30 minutes`. Each laptop checks its own records and answers "Phone 2, last seen 11:20".

**3. Lab or warehouse safety.**
Example: a worker enters a storage aisle and does not reach the exit camera. The supervisor is told, although the aisle has no camera.

**4. Car park and campus gates.**
Example: a car passes the entry gate camera but never reaches the parking camera. It may have stopped in a no-parking area.

**5. Planning before an event.**
Example: the organiser clicks Laptop A and asks what happens if it fails. The answer is "Phone 1 would move to Laptop B", or "no other laptop can take it", so they add a laptop in time.

These suit a supervised trial where people have agreed to be filmed. This is not an emergency or medical system.

## Features

| Feature | In plain words | Example |
|---|---|---|
| **Missing arrival alert** | Notices what cameras *should* have seen but did not | Left camera 1, never reached camera 2 |
| **Ask the cameras** | The question goes to the data, and only a text answer returns | `red backpack last 10 minutes` |
| **What-if rehearsal** | Tests a laptop failure on paper with the real scheduler | "Phone 1 would move to Laptop B" |
| **Control room** | Says what to do in one sentence and shows where | "Someone did not arrive. Check Main stairs." |
| **Wake the next camera** | Quiet cameras run slowly and speed up before someone arrives | Phone 2 wakes about 2 s early |
| **Trust score** | People mark each alert as real or false, and the score is calculated | "8 real, 1 false" |
| **Phone cameras** | Any phone with an IP camera app becomes a camera | Always analyses the newest picture, never old ones |
| **Predictive scheduling** | Moves work *before* a laptop is overloaded | A at 95% and rising, so new work goes to B |
| **Offline survival** | Nothing is lost during a short network failure | 35 second outage, no lost records in our test |

**An honest "I don't know".** If Phone 2 was switched off while we were waiting, the system says the arrival *could not be checked*. It does not claim that someone is missing. If a laptop does not answer a search, the result is marked incomplete.

## How we use edge computing

| Edge concept | What it means | Where we use it | Example |
|---|---|---|---|
| **Computing near the source** | Process data where it is created | Detection runs on the laptop next to the phone | Laptop A analyses Phone 1 |
| **Low latency** | Quick response because data travels less | No trip to a cloud server | Decisions stay on the local network |
| **Bandwidth saving** | Send results, not raw data | Only metadata leaves a laptop | 4.6 KB sent instead of 61 KB in our synthetic starter test |
| **Data locality and privacy** | Sensitive data stays put | Video is not sent to the Head or stored | Search returns text only |
| **Hierarchical architecture** | Layers with different jobs | Phones, then laptops, then the Head | See the diagram above |
| **Heterogeneous devices** | Different machines work together | The scheduler measures each laptop's speed, memory and load | A faster laptop can take more |
| **Resource management** | Use limited CPU and memory well | Live measurements, limited queues, scheduling | A full laptop is refused with a reason |
| **Service placement** | Choose where work should run | The scheduler scores every laptop | Laptop B chosen because A is overloaded |
| **Task offloading** | Send work to a neighbour | Peer task interface works with test tasks | Real camera work follows in INT-04 |
| **Energy saving** | Do less work when nothing happens | Quiet cameras are analysed less often | About 70% less CPU on a quiet scene in our test |
| **Proactive computing** | Prepare before the work arrives | A prediction on one laptop wakes a camera on another | Woken 1.9 s early with generated walkers |
| **Edge autonomy** | Keep working without the centre | Laptops continue and save records | Head stopped for 35 s, 263 pictures still analysed |
| **Fault tolerance** | Detect and handle failures | Heartbeats, reconnecting, honest alerts | Laptop marked offline after 6 s |
| **Federated query** | Ask many nodes, combine answers | Ask the cameras | Every laptop searches its own records |
| **Edge messaging** | Light protocols for small devices | NanoMQ, an LF Edge project, tested with a real broker | 3,000 of 3,000 test messages delivered |
| **Containers** | Package software to run anywhere | The Head and NanoMQ run in Docker | `docker compose up` |
| **Edge without the cloud** | Cloud is optional | No cloud service is used after installation | Works at a fest with no internet |

## What each module does

| Module | Job | Owner |
|---|---|---|
| CORE-01 | Laptops join securely and send heartbeats | Sujith |
| CORE-02 | Finds objects in pictures | Bhavith |
| CORE-03 | Measures CPU, memory and speed | Vignesh |
| CORE-04 | Sends messages and tasks between laptops, including NanoMQ | Harshith |
| CORE-05 | Predicts the next camera | Sujith |
| CORE-06 | Follows each person within one camera | Bhavith |
| CORE-07 | Decides which laptop should do the work | Vignesh |
| CORE-08 | Saves records safely while offline | Harshith |
| CORE-09 | Control room dashboard | Sujith |
| CORE-10 | Matches one person across cameras *(planned)* | Bhavith |
| CORE-11 | Lowers or raises quality under load *(in review)* | Vignesh |
| CORE-12 | Elects a new Head *(planned)* | Harshith |
| CORE-13 | Reads phone cameras continuously | Sujith |
| CORE-14 | Missing arrival alert | Sujith |
| CORE-15 | Ask the cameras | Sujith |
| CORE-16 | What-if rehearsal | Sujith |
| CORE-17 | Saves power and wakes the next camera | Sujith |
| CORE-18 | Remembers alerts, reviews and results | Sujith |
| CORE-19 | Encrypts connections *(planned)* | Sujith |
| CORE-20 | Learns walking times *(planned)* | Vignesh |

INT modules join cores together. **INT-01** is the Review 1 system: phone, laptop, Head and dashboard.

## The dashboard

**Watch** is for the operator. The sentence at the top is the most important thing right now. Striped paths are places no camera can see.

Watch also counts configured feeds and routes. A laptop may still answer heartbeats while its phone is disconnected. **First gap** focuses the affected camera path. Select the worker to investigate on System.

![Watch page with a generated alert and both feeds verified](images/edge-watch.png)

**Cameras** is for finding someone. A search shows pictures from every laptop that saw a match. Live cameras open as **Ghost View** first, which shows movement without a picture. Video goes straight from the laptop to the screen, and only while somebody looks.

![Search results with a picture from each laptop, on generated input](images/cameras.png)

**System** is for the technical team: connections, laptop load and the CPU forecast.

![System page with connections and a CPU chart](images/system.png)

**Results** is for the review: how reliable the alerts are, delays and a report to download.

The video comparison is an adjustable scenario. The solid bar counts metadata payloads. The striped bar estimates continuous video at the selected bitrate. See the [field guide](../review-1/field-guide.md) for physical measurements.

![Results with generated input and a modelled video comparison](images/edge-traffic.png)

*All pictures come from the demo with generated input.*

| Colour | Meaning |
|---|---|
| Teal | Working, or measured |
| Violet | Predicted |
| Red | Check now, or not working |
| Amber | Waiting or uncertain |

## Limits

- **It does not recognise faces or know who anyone is.** Track numbers are temporary.
- **It can be fooled in a crowd.** It matches "a person arrived", not "the same person arrived". Use one or two walkers in demonstrations until CORE-10 is built.
- **Alerts need a human.** Someone may have turned back, or the camera may have missed them.
- **A laptop's built-in webcam is lost with the laptop.** A phone stream could be opened by another laptop, but moving it automatically is not built yet.
- **There is one fixed Head.** If it stops, laptops keep watching but alerts pause until it returns.
- **Messages on the local network are not encrypted yet.** Use a private Wi-Fi network or hotspot.
- **The CPU forecast is not proven.** On real readings it was less accurate than assuming no change. Arrival prediction is the part that works well.
- **Accuracy is not measured yet** on real scenes with labelled video.

## Questions a reviewer may ask

**Which prediction matters most?** Predicting where a *person* goes next. It raises the alert and wakes the next camera 1.9 s early in our demo. The CPU forecast is a second idea that we measured honestly and have not proven yet.

**Why not use the cloud?** The site may have no reliable internet, video is large, and people's images should stay on site.

**What is new here?** Predicting travel between cameras, unusual activity detection and searching stored video already exist in research. Our contribution is joining arrival prediction, resource-aware scheduling, edge search and offline survival in one small system built from ordinary phones and laptops, and measuring whether it helps. See the [literature survey](../research/literature.md).

**What happens if the Head fails?** Laptops continue and save their records, then send them when the Head returns. Automatic replacement of the Head is planned as CORE-12.

**How is a missing person different from a broken camera?** The system checks whether the second camera was working for the whole waiting time. If not, it reports that it could not check.

**Why NanoMQ and not EVE?** EVE replaces a laptop's operating system, which is not practical on our personal laptops. We borrow its idea of working offline. NanoMQ is a small program that we could install and test. See the [LF Edge assessment](../research/lf-edge.md).

**Does slowing quiet cameras miss people?** They are still analysed twice a second, and one sighting switches to full speed. If the Head is away, every camera stays at full speed.

**How do you know the alerts are right?** The operator marks each one, and records any case the system missed. The Results page calculates the score and shows nothing until there is enough to calculate.

**What is real and what is simulated?** Networking, storage, scheduling and the dashboard are real. The one-command demo uses generated pictures and says so. The [evidence page](../review-1/08-prototype.md) labels every result.
