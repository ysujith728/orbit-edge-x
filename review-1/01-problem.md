# 1. Problem description and objectives

## The problem

A college fest, a lab or a car park often needs several cameras for a short time. Watching them creates two problems.

**A computing problem.** Video is large and finding people in it needs a lot of processing. Sending every video to one server makes that server and the network a bottleneck, and everything stops if it fails. Letting each laptop work alone wastes the fast ones while slow ones struggle.

**A safety problem.** Cameras only show what they can see. Stairs, corridors and corners between cameras are blind spots. If someone falls there, no camera shows it and nobody is told.

> **Example.** A visitor passes camera 1 and walks towards the basement stairs. Camera 2 is at the bottom. They never reach it. Both camera pictures look normal, so an ordinary system reports nothing.

## Why it matters

- Help can be delayed because nobody knows that anything is wrong.
- Temporary sites may have weak or no internet, so cloud analysis cannot be relied on.
- Images of people are sensitive and should stay on site.
- Ordinary phones and laptops are already available, so new equipment is not needed.

## Limits of existing approaches

| Approach | Limitation for this problem |
|---|---|
| Cloud or central server | Needs a steady connection, moves private video, and has one point of failure |
| Independent camera computers | No shared view, so a person missing *between* cameras is not noticed. Load is not shared |
| Fixed hierarchy | One controller and a fixed work plan, which react slowly to overload or failure |
| Recording and checking later | Finds the problem after the event |

## Research question

How can ordinary phones and laptops work together, without the cloud, to notice missing arrivals between cameras while balancing their load and continuing through failures?

## Objectives

| # | Objective | How we will know |
|---|---|---|
| 1 | Turn phones into continuous cameras for nearby laptops | Physical phone runs for 10 minutes, with FPS recorded |
| 2 | Analyse video on the laptop and send only text records | Bytes sent compared with the video size |
| 3 | Alert when an expected person does not reach the next camera | Missed and false alerts over labelled walks |
| 4 | Place work using predicted load and predicted arrivals | Deadline misses compared with static and reactive placement |
| 5 | Search all laptops without moving video | Answer time and bytes returned |
| 6 | Keep working when the Head, network or a laptop fails | Records lost, and time to recover |
| 7 | Show the whole system clearly to an operator | Live map changes within the heartbeat limit |

## Scope

Included: consented people or marked objects, 2 to 4 laptops, one private network. Not included: face recognition, identifying people, emergency or medical use, and cloud processing.
