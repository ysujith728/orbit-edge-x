# CORE-13 — Acceptance cases

| Case | Situation | Expected result |
|---|---|---|
| C13-T01 | A slow reader | gets the newest frame and skipped frames are counted |
| C13-T02 | The connection drops | it reconnects and frame numbers keep increasing |
| C13-T03 | The phone is unreachable | status is never `live` and FPS is unavailable |
| C13-T04 | The address holds a password | it never appears in status output |
| C13-T05 | A physical phone on the LAN | runs for 10 minutes with a recorded FPS and reconnect count. **Pending** |
