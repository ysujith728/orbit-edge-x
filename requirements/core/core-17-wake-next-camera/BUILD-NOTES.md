# CORE-17 — Build notes

Status: merged, physical evidence pending · owner Sujith · suggested reviewer Vignesh

| Date | PR | Evidence | Next step |
|---|---|---|---|
| 2026-12-30 | [PR #62](https://github.com/ysujith728/orbit-edge-x/pull/62), [PR #64](https://github.com/ysujith728/orbit-edge-x/pull/64) | 8 tests passed. With generated walkers the next camera woke 1.9 s before arrival (middle value of 3). With YOLO11n on a quiet still picture, 10 s used 60.0 and 58.9 CPU seconds at a fixed 5 FPS, and 19.0 and 16.0 at a paced 1 FPS. One Windows laptop | Physical phones. The default idle rate is 2, so the saving there is smaller than at 1 |

## Reproduce

```sh
python -m pytest -q tests/pacing
```
