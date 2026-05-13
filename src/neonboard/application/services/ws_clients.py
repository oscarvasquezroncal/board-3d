from __future__ import annotations

import threading


class WsClientsTracker:
    def __init__(self) -> None:
        self._count = 0
        self._lock = threading.Lock()

    def increment(self) -> int:
        with self._lock:
            self._count += 1
            return self._count

    def decrement(self) -> int:
        with self._lock:
            self._count = max(0, self._count - 1)
            return self._count

    @property
    def count(self) -> int:
        return self._count


__all__ = ["WsClientsTracker"]
