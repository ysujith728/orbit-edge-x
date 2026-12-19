# Review 1 prototype

Run `python -m orbit_edge demo`, then optionally follow the two-laptop commands in the main README. The threshold detector processes generated 64 × 48 grayscale frames containing a moving bright square. The expected bright-pixel count is 64. HTTP transmits only event metadata. The Head retains up to 1,000 recent unique events in memory and accepts duplicate deliveries with identical contents inside that window.

The program reports per-run measured mean processing and HTTP round-trip times, raw pixel size and JSON payload size. Payload size excludes HTTP/TCP overhead and cannot represent actual network bandwidth. This is a fixture for independent camera, transport and Head development. No camera AI, persistent offline queue, scheduler, registration heartbeat, replicated control state or TLS exists in this starter.

## Evidence to collect

- Run `python -m unittest discover -s tests -v` and save stdout.
- Repeat the demo on one host and then two physical laptops. Save JSON reports, UTC time, commit, device specifications, Wi-Fi/Ethernet and exact command.
- Verify both node IDs in the Head snapshot after running a second worker.
- Collect the real camera core's annotated detection output when available. Mark synthetic results explicitly.
- Save the review log in the documentation branch, recording failure observations and hardware limitations.

