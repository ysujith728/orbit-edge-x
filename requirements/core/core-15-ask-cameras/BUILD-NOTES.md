# CORE-15 — Build notes

Status: merged, physical evidence pending · owner Sujith · suggested reviewer Vignesh

| Date | PR | Evidence | Next step |
|---|---|---|---|
| 2026-12-30 | [PR #49](https://github.com/ysujith728/orbit-edge-x/pull/49) | Windows 11, Python 3.13.2. 17 tests passed, including real local HTTP. With real YOLO on two still pictures, `people` returned the 6 people present in 1,089 bytes. CI passed on Python 3.11 and 3.13. | Colour accuracy under real lighting |

## Reproduce

```sh
python -m pytest -q tests/search
python -m orbit_edge.search red backpack last 10 minutes
```
