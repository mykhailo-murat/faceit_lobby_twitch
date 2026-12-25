"""Bounded rolling-minute admission for authenticated match requests."""

import math
import time
from collections import deque
from collections.abc import Callable
from threading import Lock


class RollingQuota:
    def __init__(self, maximum: int, *, max_keys: int = 4096,
                 clock: Callable[[], float] = time.monotonic) -> None:
        self._maximum = maximum
        self._max_keys = max_keys
        self._clock = clock
        self._events: dict[str, deque[float]] = {}
        self._next_sweep = clock()
        self._lock = Lock()

    def reserve(self, key: str) -> int | None:
        """Return a positive retry interval when rejected, otherwise record admission."""
        with self._lock:
            now = self._clock()
            if now >= self._next_sweep or (key not in self._events and len(self._events) >= self._max_keys):
                self._events = {k: history for k, history in self._events.items()
                                if history and history[-1] > now - 60}
                self._next_sweep = now + 60
            if key not in self._events and len(self._events) >= self._max_keys:
                earliest = min(history[-1] for history in self._events.values())
                return max(1, math.ceil(earliest + 60 - now))
            history = self._events.setdefault(key, deque())
            while history and history[0] <= now - 60:
                history.popleft()
            if len(history) >= self._maximum:
                return max(1, math.ceil(history[0] + 60 - now))
            history.append(now)
            return None
