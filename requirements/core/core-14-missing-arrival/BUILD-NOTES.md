# CORE-14 — Build notes

Status: merged, physical evidence pending · owner Sujith · suggested reviewer Bhavith

| Date | PR | Evidence | Next step |
|---|---|---|---|
| 2026-12-30 | [PR #48](https://github.com/ysujith728/orbit-edge-x/pull/48) | Windows 11, Python 3.13.2. 10 tests passed on synthetic events. The live demo produced one arrival and one missing alert as designed. CI passed on Python 3.11 and 3.13. | False alert rate with real cameras. It matches by label and time, so crowds need CORE-10 |
| 2026-12-30 | [PR #76](https://github.com/ysujith728/orbit-edge-x/pull/76), `5ea5ca4` | Windows 11, Python 3.13.2. Four independent tests of the walk plan and scoring rules passed, including silence, abstentions and incomplete pairs. [Procedure](../../../review-1/field-guide.md) | The tool evaluates operator records. No physical observations collected here. C14-T06 remains open |

## Reproduce

```sh
python -m pytest -q tests/arrival
python -m orbit_edge.arrival
```
