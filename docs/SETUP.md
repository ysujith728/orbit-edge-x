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

Edit `examples/two-phones.json`. The supplied file means: when someone leaves `phone-1` on the right side, expect them at `phone-2` within 1 to 8 seconds.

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

## 5. Start everything

Find each laptop's address with `ipconfig` (Windows) or `ip addr` (Linux). Here A is `192.168.1.10` and B is `192.168.1.11`.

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

**Laptop A, terminal 3: the dashboard**

```sh
cd dashboard
npm ci
npm run dev
```

Open http://127.0.0.1:5173 on laptop A and choose **Live API**.

No phone available? Use `--camera phone-1=webcam:0`, a clip with `--camera phone-1=clip.mp4`, or a picture sent as live video with `python -m orbit_edge.live fake-phone --image picture.jpg`.

## 6. Demonstrate it

1. Show the live map with everything connected.
2. One person walks from phone 1 to phone 2. The dashed line appears and clears.
3. The person walks past phone 1 and stops before phone 2. Wait for the alert.
4. Ask: `person last 5 minutes`.
5. Click a laptop and choose **What if this laptop fails?**
6. Stop laptop B's worker with Ctrl+C. After 6 seconds its lines turn red.
7. Start it again and watch it return.

## If something goes wrong

| What you see | Try this |
|---|---|
| Worker says the Head refused it | The join token differs between laptops |
| `head_reachable` stays false | Check the address, and allow Python through the firewall on **private** networks (port 8765 on A) |
| Search says a laptop is unavailable | Allow port 8766 on that laptop, and check `--advertise` |
| Camera shows waiting | Open the stream address in a browser. Check the phone has not gone to sleep |
| Very slow pictures | Lower the resolution in the phone app, or add `--max-fps 3` |
| No dashed line | The person must first be seen outside the exit zone and then walk into it |
| Dashboard cannot connect | Open it on the Head's own laptop, using `127.0.0.1` |

## Docker

This runs the Head and NanoMQ in containers on one computer. Set the join token first.

```sh
docker compose up --build
```

Its ports are open only to the same computer. For several laptops, run the Head as in step 5.

To repeat the NanoMQ comparison:

```sh
docker compose up -d nanomq
python -m pip install -r requirements/nanomq.txt
python -m orbit_edge.transport.benchmark
```
