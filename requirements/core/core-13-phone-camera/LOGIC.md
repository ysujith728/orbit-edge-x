# CORE-13 — Processing logic

1. Check the address and remove any password from the version shown to people.
2. Read frames on a separate thread and keep only the newest one.
3. Count each frame that is replaced before it was analysed.
4. On a lost connection, report `reconnecting` and retry with growing pauses, from 0.5 s up to 5 s.
5. Report FPS only when at least two recent frames exist.
