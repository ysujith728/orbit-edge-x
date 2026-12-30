# INT-01 — Acceptance checks

First run `python -m orbit_edge.live check` on every laptop.

Run each check once on one computer and once with two phones and two laptops.

| Case | Procedure | Expected |
|---|---|---|
| I01-T01 | Start the Head and both workers | Both laptops and phones appear on the live map |
| I01-T02 | Start a worker with a wrong token | Refused, and it never appears |
| I01-T03 | Let at least 20 records arrive | Correct laptop and camera on each, no duplicates |
| I01-T04 | Walk from phone 1 to phone 2 | Dashed line appears, then clears with no alert |
| I01-T05 | Walk past phone 1 and stop | One missing arrival alert after the deadline |
| I01-T06 | Switch phone 2 off, then walk past phone 1 | "Could not be checked", not missing |
| I01-T07 | Ask `person last 5 minutes` | Correct sightings, and any offline laptop is named |
| I01-T08 | Stop one worker | Its lines turn red within about 6 seconds |
| I01-T09 | Stop the Head for 30 seconds | Analysis continues and no records are lost |
| I01-T10 | Watch phone 2 while someone leaves phone 1 | It changes to "Awake for an arrival" before they appear |
| I01-T11 | Review every alert, then run `live report` | Score and report saved with the results |

Record whether the pictures were real or generated, the devices, the code version and the measured times. Never report generated input as physical evidence.
