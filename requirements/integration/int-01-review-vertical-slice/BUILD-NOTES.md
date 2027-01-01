# INT-01 — Build notes

Active, works on one computer · Sujith accountable · Harshith reviewing

| Date | Component commits | Mode/topology | Result | Remaining work |
|---|---|---|---|---|
| 2026-12-19 | — | — | Pending prerequisites | Prepare contract fixtures |
| 2026-12-30 | `main` after [PR #53](https://github.com/ysujith728/orbit-edge-x/pull/53) | One Windows computer. Generated pictures, and YOLO on photographs | 7 end-to-end tests passed. 35 s Head outage: 263 pictures analysed, 211 records kept, 0 dropped, backlog cleared in 5.3 s. Head container healthy. Details in the [prototype page](../../../review-1/08-prototype.md) | Two physical phones and two laptops |
| 2026-12-30 | `main` after [PR #65](https://github.com/ysujith728/orbit-edge-x/pull/65) | One Windows computer, generated pictures | 14 live tests passed. Next camera woken 1.9 s early. Picture to Head 13 ms, 95% within 34 ms. Head container serves the dashboard and reports healthy | Two physical phones and two laptops |
| 2027-01-01 | `feature/core-15-visual-search` | One Windows computer, generated pictures | `python -m orbit_edge.live rehearse`: I01-T01 to I01-T11 passed, and 2 video checks. 30 s Head outage: 177 records waited, 0 lost. Stopped laptop shown after 5.4 s | The same checks with phones and two laptops, using `field-check` |
| 2027-01-02 | `integration/int-01-isolated-trials` | Two to five Docker containers on one Windows computer, public pedestrian video, YOLO11n | Edge sent 38 KB/s and central video 711 KB/s. 30 s network cut to the Head: 0 dropped, 0 repeated. Lost phone gave "could not be checked" and no false alert. NanoMQ lost 2 of 1,500 confirmed records when its broker restarted. Details in the [prototype page](../../../review-1/08-prototype.md) | Two physical phones and two laptops (#14) |
