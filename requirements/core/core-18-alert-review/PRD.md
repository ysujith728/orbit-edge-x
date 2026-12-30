# CORE-18 — Alert log, operator reviews and run report

Owner **Sujith** · suggested reviewer Harshith · due 2027-01-04 · SORs SOR-23

**Review 1** · [Milestone M03](https://github.com/ysujith728/orbit-edge-x/milestone/3) · [Issue #59](https://github.com/ysujith728/orbit-edge-x/issues/59) · Merged. Physical check pending

## Outcome

Alerts survive a restart of the Head. The operator records what they found, which measures how far the alerts can be trusted. One command saves a report of the run.

**Example.** An alert says that someone did not reach the first floor. A volunteer finds them resting on the stairs and presses "Really did not arrive". The Results page now shows 1 real alert and 0 false.

- Input: Alerts from CORE-14, operator reviews, and cases the system missed.
- Output: Saved alerts, a score, and a report as JSON and as a readable document.
- Used by: CORE-09 Results page, INT-01, later CORE-20, INT-03 and INT-06.

[Design](DESIGN.md) · [Logic](LOGIC.md) · [Test cases](TEST-CASES.md) · [Build notes](BUILD-NOTES.md)
