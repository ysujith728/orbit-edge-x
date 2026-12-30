# CORE-13 — Build notes

Status: merged, physical evidence pending · owner Sujith · suggested reviewer Bhavith

| Date | PR | Evidence | Next step |
|---|---|---|---|
| 2026-12-30 | [PR #47](https://github.com/ysujith728/orbit-edge-x/pull/47) | Windows 11, Python 3.13.2. 7 tests passed. OpenCV also read two local 30 FPS MJPEG streams of still pictures in the INT-01 run. CI passed on Python 3.11 and 3.13. | Physical phone run |

## Reproduce

```sh
python -m pytest -q tests/edge_ai/test_phone_stream.py
```
