# CORE-09 — Command Center

The control room for ORBIT-EDGE X, built with React and TypeScript.

| Page | Purpose |
|---|---|
| Watch | Site map, alerts, search, coverage gaps, worker shortcuts and recent activity |
| System | Connections, laptop load with a forecast, and what happened |
| Results | Alert quality, traffic scenario, delays and the downloadable run report |

## Use it with the Head

```sh
npm ci
npm run build
```

The Head serves the built page at http://127.0.0.1:8765. It opens with live data.

## Work on it

```sh
npm run dev
npm test
npm run build
npx playwright install chromium
npm run test:e2e
```

Open http://127.0.0.1:5173. It starts with **sample data**, clearly labelled. The bar at the bottom switches between sample and live data, and can simulate a silent laptop, a missing update or a lost connection.

## Trace a coverage gap

Watch shows one review at a time. Use the time and location selector or arrows to browse recent alerts. Entering a note pins the selected alert so an incoming event cannot take its place. **View latest open alert** returns to the newest pending review. Drafts are temporary and stay with their alert while you browse the queue on Watch. Submit the review before changing pages or data sources.

An open alert and a new arrival prediction can share the same route. The red area marks the unresolved check, while the violet countdown refers to the next arrival. Larger sites list route details below the camera positions. Use the source button in the header to reach the connection controls.

Choose **2 laptops** and **Camera outage** in Sample mode. Both workers stay active while one feed fails. The route loses coverage. **First gap** focuses the affected path. Select it to inspect the worker on System and run a read-only failure rehearsal. If no worker has joined there is nothing to inspect yet.

Verified feeds require a matching live stream and a fresh active worker. A route needs both endpoints. These checks say nothing about detector accuracy or who arrived. The coverage list includes cameras named in the layout even if they have never joined. On a disconnect the headline marks the display as last known and the summary pauses.

## Compare data movement

Results reads the existing Head report. Adjust the number of continuous streams and Mbps per stream. The striped bar is a model of video forwarded to a central processor for the reported duration. The solid bar is the Head's track and stream request body count in bytes. Inputs change only the model. Both the built-in sample and generated Head demo use artificial inputs.

Real LAN traffic needs independent interface counters, a matched time window and the same source workload. The dashboard cannot establish network savings, energy consumption or production readiness.

## How data arrives

The page opens a WebSocket, loads one full snapshot, then applies numbered changes in order. A gap in the numbers causes a fresh snapshot. The formats are checked in `src/contracts.ts` and described in the [shared contracts](../architecture/contracts.md). Fields that an older Head does not send are treated as missing, and a missing measurement is shown as "Unavailable", never as zero.

## Design rules

- Teal is working or measured, violet is predicted, red needs a check and amber is uncertain. Words always accompany the colour.
- The two chart colours passed a colour-blindness check in both themes. Check again before changing them.
- Labels use names that people know, from the `site` section of the layout file.
- Every page must fit a 390 pixel wide phone.
