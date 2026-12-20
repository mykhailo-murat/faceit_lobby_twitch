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

    def reserve(self, channel_id: str) -> None:
        with self._lock:
            now = self._clock()
            attempts = self._attempts.setdefault(channel_id, deque())
            while attempts and attempts[0] <= now - 60:
                attempts.popleft()
            if len(attempts) >= 10:
                raise RateLimitExceeded(math.ceil(attempts[0] + 60 - now))
            attempts.append(now)
