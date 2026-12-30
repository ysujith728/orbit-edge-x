# CORE-17 — Processing logic

1. A camera with nobody in view runs at the idle rate, 2 pictures per second by default.
2. Seeing something switches it to the active rate, 5 by default, and holds it for 3 seconds.
3. Each laptop asks the Head every 0.5 s whether someone is expected, and until when.
4. A wake message interrupts the pause, so the change is immediate.
5. If the Head is away nobody can give a warning, so the camera stays at the active rate.
6. `--idle-fps` equal to `--max-fps` switches pacing off for comparison.
