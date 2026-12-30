# CORE-09 — Command Center

Standalone React and TypeScript operations console for ORBIT-EDGE X. It starts in explicitly labeled fixture mode and displays a dynamic membership topology, logical Head, resource metrics, camera inventory and decision/recovery timeline. Choose one to five nodes or simulate stale data, no active leader, a missing event sequence and a disconnected stream. Select a worker to inspect its details.

Requires Node 22.12+ (CI uses Node 24).

```sh
cd dashboard
npm ci
npm run dev
npm test
npm run build
npx playwright install chromium
npm run test:e2e
```

## Integration contract

Live API mode connects to GET /v1/snapshot and WebSocket /v1/events/live using an HTTP(S) API origin and browser session credentials. The dashboard expects the combined version-one snapshot (schema_version, sequence, timestamp_ms, leader_id, nodes, cameras and activity). The typed structures and runtime validators are in `src/contracts.ts`. Node telemetry is optional with null for unavailable readings. The combined snapshot adapter, authentication and event stream will be supplied by INT-02 / INT-05. The standalone CORE-01 and Review 1 endpoints do not yet provide that combined wire format.

The stream opens before fetching a snapshot. Events buffer while the request completes and are applied in order after the snapshot. Duplicates are ignored, a sequence gap or invalid/failed stream triggers reconnection and a fresh snapshot, and older or equal-timestamp telemetry never replaces a newer accepted sample. Removed nodes and cameras leave the displayed inventory, and the activity timeline retains the latest 100 timestamped entries. Disconnects retain the last known snapshot with visible connection state and timestamps; mode changes clear the previous data immediately. Active nodes with a six-second-old heartbeat or timestamps more than two seconds ahead of the viewer clock appear stale. Clock alignment and physical topology validation remain integration tests. No media or raw camera preview is invented: camera cards show inventory only.

Fixture measurements and activity labels are synthetic. Real LAN and browser-to-Head verification, live preview policy, mutations, Chaos Lab and benchmarking are integration work.
