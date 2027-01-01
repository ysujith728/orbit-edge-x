# CORE-15 — Build notes

Status: merged, physical evidence pending · owner Sujith · suggested reviewer Vignesh

| Date | PR | Evidence | Next step |
|---|---|---|---|
| 2026-12-30 | [PR #49](https://github.com/ysujith728/orbit-edge-x/pull/49) | Windows 11, Python 3.13.2. 17 tests passed, including real local HTTP. With real YOLO on two still pictures, `people` returned the 6 people present in 1,089 bytes. CI passed on Python 3.11 and 3.13. | Colour accuracy under real lighting |
| 2027-01-01 | `feature/core-15-visual-search` | Search shows pictures and clips straight from each laptop. Ghost View sends 17 body points per person. Colour names right for 45 of 64 people in labelled photographs, 13 more unknown. Labels were made by eye with an AI assistant. Details in the [prototype page](../../../review-1/08-prototype.md) | Ghost View on a physical phone (#79) |

## Reproduce

```sh
python -m pytest -q tests/search
python -m orbit_edge.search red backpack last 10 minutes
```
