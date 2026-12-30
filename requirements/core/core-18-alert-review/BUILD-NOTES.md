# CORE-18 — Build notes

Status: merged, physical evidence pending · owner Sujith · suggested reviewer Harshith

| Date | PR | Evidence | Next step |
|---|---|---|---|
| 2026-12-30 | [PR #63](https://github.com/ysujith728/orbit-edge-x/pull/63), [PR #64](https://github.com/ysujith728/orbit-edge-x/pull/64) | 4 store tests and 7 operator tool tests passed, including a restart and refused requests. A report was saved from the running demo | Save the report of the physical run |

## Reproduce

```sh
python -m pytest -q tests/incidents
python -m orbit_edge.live report
```
