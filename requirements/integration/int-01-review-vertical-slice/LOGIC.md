# INT-01 — Integration flow

1. A worker joins the Head with the join token and learns the Head's time.
2. For each camera it takes the newest picture, finds objects and tracks them.
3. It stores a search record locally and puts a text record in its outbox.
4. While the Head answers, the outbox is delivered. Otherwise records wait on disk.
5. The Head checks that the laptop owns the camera and ignores duplicates.
6. The Head predicts the next camera, waits for the arrival and raises an alert if it is missed.
7. The dashboard receives the state once, then only the changes.
8. Searches go from the Head to every laptop. What-if questions use the scheduler on a copy of the state.
