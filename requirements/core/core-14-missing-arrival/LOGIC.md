# CORE-14 — Processing logic

1. A handover hint starts an expected arrival with a deadline.
2. While the person is still visible at the first camera, the deadline moves forward.
3. A **new** track with the same label at the next camera completes the oldest waiting arrival.
4. If the deadline passes and the next camera worked for the whole wait, the status is `missing`.
5. If the next camera was down at any time, the status is `unverifiable`.
6. A later sighting changes `missing` to `arrived_late`.
7. A similar person reappearing at the first camera is noted, but never cancels the alert.
