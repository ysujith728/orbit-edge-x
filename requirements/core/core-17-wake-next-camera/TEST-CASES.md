# CORE-17 — Acceptance cases

| Case | Situation | Expected result |
|---|---|---|
| C17-T01 | Empty scene, then a person | idle, then active at once |
| C17-T02 | Someone is predicted | only the laptop that owns the next camera is woken |
| C17-T03 | The Head is away | the camera is on guard at the active rate |
| C17-T04 | Quiet scene with the real detector | CPU time compared with a fixed rate |
| C17-T05 | Physical phones and walkers | early wake time for 20 walks. **Pending** |
