# INT-01 — Live edge slice: phone, laptop, Head and dashboard

Owner **Sujith** · reviewer Harshith · due 2027-01-04 · SORs SOR-01,02,04,05,07,09,10,12,17 to 23

**Review 1** · [Milestone M03](https://github.com/ysujith728/orbit-edge-x/milestone/3) · [Issue #14](https://github.com/ysujith728/orbit-edge-x/issues/14) · Active. Physical run pending

This is the Review 1 system. It joins CORE-01 to CORE-09 and CORE-13 to CORE-18, using the INT-02 server.

**Example.** Two phones stream to two laptops. A teammate walks from one to the other, then stops half way on a second walk. The dashboard shows the first arrival and alerts for the second.

## Acceptance

| Check | One computer | Two laptops with phones |
|---|---|---|
| Laptops join, and a wrong token is refused | Passed | Pending |
| At least 20 records reach the Head with the correct laptop and camera | Passed | Pending |
| Live CPU, memory, FPS and delay are shown | Passed | Pending |
| An arrival and a missing arrival are told apart | Passed, generated pictures | Pending |
| A stopped laptop turns red within about 6 s | Passed | Pending |
| No records are lost when the Head stops for 30 s | Passed, 35 s | Pending |
| The next camera wakes before the person arrives | Passed, 1.9 s early, generated pictures | Pending |
| Alerts can be reviewed and a report saved | Passed | Pending |

[Design](DESIGN.md) · [Logic](LOGIC.md) · [Test cases](TEST-CASES.md) · [Build notes](BUILD-NOTES.md) · [Setup guide](../../../docs/SETUP.md)
