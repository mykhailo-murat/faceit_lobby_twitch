import math
import time
from collections import deque
from collections.abc import Callable
from threading import Lock


class RateLimitExceeded(Exception):
    def __init__(self, retry_after: int) -> None:
        super().__init__("rate_limit_exceeded")
        self.retry_after = retry_after


class VerificationQuota:
    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self._clock = clock
        self._lock = Lock()
        self._attempts: dict[str, deque[float]] = {}
        self._next_sweep = self._clock() + 60

    def reserve(self, channel_id: str) -> None:
        with self._lock:
            now = self._clock()
            if now >= self._next_sweep:
                expired = [channel for channel, history in self._attempts.items()
                           if not history or history[-1] <= now - 60]
                for channel in expired:
                    del self._attempts[channel]
                self._next_sweep = now + 60
            attempts = self._attempts.setdefault(channel_id, deque())
            while attempts and attempts[0] <= now - 60:
                attempts.popleft()
            if len(attempts) >= 10:
                raise RateLimitExceeded(math.ceil(attempts[0] + 60 - now))
            attempts.append(now)
