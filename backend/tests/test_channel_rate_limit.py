from concurrent.futures import ThreadPoolExecutor

import pytest


def test_rolling_window_and_channel_independence():
    from app.channels.rate_limit import RateLimitExceeded, VerificationQuota

    now = [0.0]
    quota = VerificationQuota(clock=lambda: now[0])
    for _ in range(10):
        quota.reserve("a")
    quota.reserve("b")
    now[0] = 45.2
    with pytest.raises(RateLimitExceeded) as failure:
        quota.reserve("a")
    assert failure.value.retry_after == 15
    now[0] = 60
    quota.reserve("a")


def test_concurrent_reservations_do_not_exceed_ten():
    from app.channels.rate_limit import RateLimitExceeded, VerificationQuota

    quota = VerificationQuota(clock=lambda: 100)

    def reserve(_):
        try:
            quota.reserve("a")
            return True
        except RateLimitExceeded:
            return False

    with ThreadPoolExecutor(max_workers=20) as workers:
        assert sum(workers.map(reserve, range(30))) == 10


def test_inactive_channel_buckets_are_expired_globally():
    from app.channels.rate_limit import VerificationQuota

    now = [0.0]
    quota = VerificationQuota(clock=lambda: now[0])
    quota.reserve("inactive")
    now[0] = 59
    quota.reserve("active")
    now[0] = 60
    quota.reserve("new")
    assert set(quota._attempts) == {"active", "new"}
