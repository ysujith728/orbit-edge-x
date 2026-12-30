# CORE-09 — Command Center

The control room for ORBIT-EDGE X, built with React and TypeScript.

| Page | Purpose |
|---|---|
| Watch | What to do now, the site map, alerts and questions |
| System | Connections, laptop load with a forecast, and what happened |
| Results | How reliable the alerts are, delays, and a report to download |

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

## How data arrives

The page opens a WebSocket, loads one full snapshot, then applies numbered changes in order. A gap in the numbers causes a fresh snapshot. The formats are checked in `src/contracts.ts` and described in the [shared contracts](../architecture/contracts.md). Fields that an older Head does not send are treated as missing, and a missing measurement is shown as "Unavailable", never as zero.

## Design rules

- Teal is working or measured, violet is predicted, red needs a check and amber is uncertain. Words always accompany the colour.
- The two chart colours passed a colour-blindness check in both themes. Check again before changing them.
- Labels use names that people know, from the `site` section of the layout file.
- Every page must fit a 390 pixel wide phone.
