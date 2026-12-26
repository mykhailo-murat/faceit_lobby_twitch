"""Deterministic match verification timing and process-local provider admission."""

from collections import deque
from dataclasses import dataclass

OBSERVATION_MS = 15 * 60_000
GRACE_MS = 60_000
ACTIVE_INTERVAL_MS = 15_000
PREPARATION_INTERVAL_MS = 5_000
BACKOFF_MS = (5_000, 10_000, 20_000, 30_000)


@dataclass(frozen=True)
class VerificationDecision:
    work_state: str
    next_due_at_ms: int | None
    consecutive_failures: int
    last_outcome: str
    first_failure_at_ms: int | None


def next_verification(kind: str, *, now_ms: int, observation_started_at_ms: int | None,
                      previously_active: bool, consecutive_failures: int,
                      first_failure_at_ms: int | None) -> VerificationDecision:
    if kind == "terminal":
        return VerificationDecision("stopped_terminal", None, 0, "terminal", first_failure_at_ms)
    if kind == "eligible":
        return VerificationDecision("scheduled", now_ms + ACTIVE_INTERVAL_MS, 0, "eligible", None)

    failure = kind in ("unsuccessful", "contradictory")
    if kind == "preparing":
        outcome = "invalid" if previously_active else "preparing"
        failures = 0
        interval = ACTIVE_INTERVAL_MS if previously_active else PREPARATION_INTERVAL_MS
    elif failure:
        outcome = "unavailable" if kind == "unsuccessful" else "invalid"
        failures = min(consecutive_failures + 1, 4)
        interval = BACKOFF_MS[failures - 1]
        if previously_active and kind == "unsuccessful" and first_failure_at_ms is None:
            first_failure_at_ms = now_ms
    else:
        raise ValueError("Unknown verification outcome")

    next_due = now_ms + interval
    if not previously_active:
        deadline = (observation_started_at_ms if observation_started_at_ms is not None else now_ms)
        deadline += OBSERVATION_MS
        if failures >= 4 or next_due >= deadline:
            return VerificationDecision("exhausted", None, failures,
                                        "unavailable" if failure else outcome, first_failure_at_ms)
    return VerificationDecision("scheduled", next_due, failures, outcome, first_failure_at_ms)


class ProviderAdmission:
    """The single scheduler uses a monotonic millisecond clock for its admission window."""

    def __init__(self, maximum: int = 30, window_ms: int = 60_000) -> None:
        if maximum < 1 or window_ms < 1:
            raise ValueError("Invalid provider admission limit")
        self._max = maximum
        self._window = window_ms
        self._starts: deque[int] = deque()
        self._in_flight = False
        self._cooldown_until = 0

    def ready(self, now_ms: int) -> bool:
        while self._starts and self._starts[0] <= now_ms - self._window:
            self._starts.popleft()
        return not self._in_flight and now_ms >= self._cooldown_until and len(self._starts) < self._max

    def ready_for_statistics(self, now_ms: int) -> bool:
        # Reserve capacity for verification that may become due between history requests.
        return self.ready(now_ms) and len(self._starts) < max(1, self._max - 10)

    def try_start(self, now_ms: int) -> bool:
        if not self.ready(now_ms):
            return False
        self._starts.append(now_ms)
        self._in_flight = True
        return True

    def finish(self, now_ms: int, retry_after: int | None = None) -> None:
        self._in_flight = False
        if retry_after is not None and retry_after >= 0:
            self._cooldown_until = max(self._cooldown_until, now_ms + retry_after * 1000)
