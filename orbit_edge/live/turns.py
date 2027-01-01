"""A lock that serves threads in the order they asked.

A plain lock lets a busy camera take the detector again before a waiting thread wakes up.
"""

from threading import Condition


class Turns:
    def __init__(self) -> None:
        self._changed = Condition()
        self._next_ticket = 0
        self._serving = 0

    def __enter__(self) -> "Turns":
        with self._changed:
            ticket = self._next_ticket
            self._next_ticket += 1
            self._changed.wait_for(lambda: self._serving == ticket)
        return self

    def __exit__(self, *_error: object) -> None:
        with self._changed:
            self._serving += 1
            self._changed.notify_all()
