# Setup guide

Start with the [one-computer demo](../README.md#try-it-on-one-computer). Then follow these steps for real phones and two laptops.

## You need

- Two laptops with Python 3.11 or newer. Laptop A also runs the Head and dashboard.
- One or two phones with an app that shares the camera as an HTTP or RTSP video stream, often called an "IP camera" app.
- One private Wi-Fi network or phone hotspot for all devices.
- Permission from everyone who will be filmed.

## 1. Prepare both laptops

```sh
git clone https://github.com/ysujith728/orbit-edge-x
cd orbit-edge-x
python -m pip install -r requirements-dev.txt -r requirements-edge-ai.txt
```

The first run downloads the YOLO model, so do this before you go offline.

## 2. Start the phone cameras

Start the server in each phone's app, set a password if it offers one, and note the video address. It looks like `http://192.168.1.21:8080/video`. Open it in a laptop browser to check it. Keep phones on a charger.

## 3. Describe the camera layout

Edit `examples/two-phones.json`. Change `site` to your own names. `name` is what people see, `x` and `y` place a camera on the map from 0 to 100, and each hidden area names the place between two cameras. The alert uses that name.

The supplied route means: when someone leaves `phone-1` on the right side, expect them at `phone-2` within 1 to 8 seconds.

| Field | Meaning |
|---|---|
| `exit_zone` | Part of the picture people leave from. 0 is left or top and 1 is right or bottom |
| `direction` | `left`, `right`, `up` or `down` |
| `transit_min_ms`, `transit_max_ms` | Shortest and longest normal walking time, in milliseconds |

Walk the route a few times with a stopwatch and use those times.

## 4. Set the secret tokens

Use the **same** join token on both laptops, and a **different** node token on each. Both need at least 16 characters. Never put them in Git.

Windows PowerShell:

```powershell
$env:ORBIT_TESTBED_JOIN_TOKEN = "choose-a-long-secret"
$env:ORBIT_TESTBED_NODE_TOKEN = "different-on-each-laptop"
```

macOS or Linux:

```sh
export ORBIT_TESTBED_JOIN_TOKEN="choose-a-long-secret"
export ORBIT_TESTBED_NODE_TOKEN="different-on-each-laptop"
```

## 5. Check each laptop

```sh
python -m orbit_edge.live check --camera phone-1=http://192.168.1.21:8080/video
```

It prints `OK` or `FIX` for each item, with the solution, and shows this laptop's address. On laptop B, add `--head http://192.168.1.10:8765` after the Head has started.

## 6. Start everything

Here A is `192.168.1.10` and B is `192.168.1.11`.

**Laptop A, once: build the dashboard**

```sh
cd dashboard
npm ci
npm run build
cd ..
```

**Laptop A, terminal 1: the Head**

```sh
python -m orbit_edge.live head --lan --topology examples/two-phones.json
```

**Laptop A, terminal 2: its worker**

```sh
python -m orbit_edge.live worker --node laptop-a --head http://192.168.1.10:8765 --host 0.0.0.0 --advertise 192.168.1.10 --camera phone-1=http://192.168.1.21:8080/video
```

**Laptop B: its worker**

```sh
python -m orbit_edge.live worker --node laptop-b --head http://192.168.1.10:8765 --host 0.0.0.0 --advertise 192.168.1.11 --camera phone-2=http://192.168.1.22:8080/video
```

Open http://127.0.0.1:8765 on laptop A.

**Video.** Each laptop keeps pictures with a detection in memory for 10 minutes, so a search can show them. Change this with `--clip-minutes 5`, or use `--clip-minutes 0` to keep none. Nothing is saved to disk and stopping the worker deletes everything. Tell the people being filmed that clips can be viewed on the dashboard.

**Ghost View.** Live cameras open as moving figures first. This uses a second model, `yolo11n-pose.pt`, which downloads the first time a worker starts, so do that before you go offline. It runs only while somebody watches and takes turns with detection. Use `--pose-model none` to turn it off.

No phone available? Use `--camera phone-1=webcam:0`, a clip with `--camera phone-1=clip.mp4`, or a picture sent as live video with `python -m orbit_edge.live fake-phone --image picture.jpg`.

## 7. Demonstrate it

1. On **Watch**, show "All clear" and the site map.
2. One person walks from phone 1 to phone 2. A dot moves along the hidden area and phone 2 wakes up early.
3. The person walks past phone 1 and stops before phone 2. Wait for the alert.
4. Press **Really did not arrive**.
5. Ask: `person last 5 minutes`.
6. On **System**, choose a laptop and **What if this laptop fails?**
7. Stop laptop B's worker with Ctrl+C. After 6 seconds its lines turn red. Start it again.
8. On **Results**, show the score and the delay.

On a projector, press the **Projector size** button.

## 8. Save the results

For the acceptance run, start this on laptop A while the Head is running. It says what to do, checks each step by itself and saves `runtime/field-check/acceptance.md`:

```sh
python -m orbit_edge.live field-check
```

Practise first on one computer with `python -m orbit_edge.live rehearse`. It takes about 40 seconds.

For the measurements alone:

```sh
python -m orbit_edge.live report
```

This saves the measurements in the `runtime` folder. Copy the readable file into your notes.

## If something goes wrong

| What you see | Try this |
|---|---|
| Worker says the Head refused it | The join token differs between laptops |
| `head_error` starts with 409 | That camera or laptop name still belongs to another laptop or token. Use the same names and node token as before, or restart the Head |
| `head_reachable` stays false | Check the address, and allow Python through the firewall on **private** networks (port 8765 on A) |
| Search says a laptop is unavailable | Allow port 8766 on that laptop, and check `--advertise` |
| Search finds a match but shows no picture | Open port 8766 on that laptop for **private** networks. Pictures go straight from it to laptop A's browser |
| Camera shows waiting | Open the stream address in a browser. Check the phone has not gone to sleep |
| Very slow pictures | Lower the resolution in the phone app, or add `--max-fps 3` |
| No dashed line | The person must first be seen outside the exit zone and then walk into it |
| The dashboard page is missing | Build it on the Head laptop (step 6), then restart the Head |
| Dashboard cannot connect | Open it on the Head's own laptop, using `127.0.0.1` |

## Docker

This runs the Head and NanoMQ in containers on one computer. Set the join token first.

```sh
docker compose up --build
```

Open http://127.0.0.1:8765. The dashboard is included, so Node.js is not needed. Its ports are open only to the same computer. For several laptops, run the Head as in step 6.

To repeat the NanoMQ comparison:

```sh
docker compose up -d nanomq
python -m pip install -r requirements/nanomq.txt
python -m orbit_edge.transport.benchmark
```
