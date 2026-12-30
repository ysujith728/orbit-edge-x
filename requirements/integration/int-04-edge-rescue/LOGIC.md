# INT-04 — Processing logic

1. A laptop is offline for 6 seconds.
2. For each of its phone cameras, ask the scheduler for the best remaining laptop.
3. Raise the epoch and send the take-over command.
4. The new laptop opens the stream and reports live. If it cannot, try the next one once.
5. When the old laptop returns, its old epoch is refused. Hand back only if that helps.
6. Waits that overlapped the gap become "could not be checked".
