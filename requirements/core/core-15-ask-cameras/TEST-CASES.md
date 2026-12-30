# CORE-15 — Acceptance cases

| Case | Situation | Expected result |
|---|---|---|
| C15-T01 | `red bag last 5 minutes near canteen` | finds backpacks, handbags and suitcases, and reports `near` and `canteen` as unused |
| C15-T02 | One laptop offline | the result is marked incomplete and names it |
| C15-T03 | Wrong token | 401 |
| C15-T04 | Restart | earlier sightings remain and track numbers do not clash |
| C15-T05 | Mixed colours | colour is unknown, not guessed |
| C15-T06 | Labelled real pictures | colour accuracy is recorded. **Pending** |
