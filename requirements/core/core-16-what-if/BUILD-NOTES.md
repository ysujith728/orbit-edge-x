# CORE-16 — Build notes

Status: merged, physical evidence pending · owner Sujith · suggested reviewer Vignesh

| Date | PR | Evidence | Next step |
|---|---|---|---|
| 2026-12-30 | [PR #50](https://github.com/ysujith728/orbit-edge-x/pull/50) | Windows 11, Python 3.13.2. 6 tests passed on synthetic workers. CI passed on Python 3.11 and 3.13. | Automatic movement of cameras is INT-04, so the rehearsal cannot yet be compared with reality |

## Reproduce

```sh
python -m pytest -q tests/whatif
python -m orbit_edge.whatif
```
