# CORE-07 — Build notes

Independent implementation ready for review · owner Vignesh · reviewer Harshith

Run `python -m pytest -q tests/scheduler` (9 tests passed on Windows with Python 3.11) and `python -m orbit_edge.scheduler --mode predictive`. The CLI also accepts `--mode static`, `--mode reactive`, and `--input request.json` for a v1 request.

The synthetic fixture gives worker-a rising CPU readings of 10%, 25%, and 40%, and worker-b readings of 51%, 50%, and 49%. Static rotation zero and reactive choose worker-a. Predictive chooses worker-b with forecast CPU pressure 0.47875 compared with 0.56875 for worker-a. Both predict completion in 105 ms. These values are fixture inputs and model estimates.

The decision echoes task and epoch identifiers, lists candidate reasons, and requires an atomic reservation. The in-memory reservation is scoped to one process and expires at the task deadline. Forecast and network estimates require calibration with real worker profiles. INT-02 and INT-04 track transport, dashboard and physical acceptance.
