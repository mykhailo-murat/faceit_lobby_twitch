from importlib.util import find_spec


def policy():
    assert find_spec("app.matches.verification_policy") is not None, "Verification policy missing"
    from app.matches import verification_policy
    return verification_policy


def decision(kind, now=100, failures=0, active=False, first_failure=None, observation=0):
    return policy().next_verification(
        kind, now_ms=now, observation_started_at_ms=observation,
        previously_active=active, consecutive_failures=failures,
        first_failure_at_ms=first_failure,
    )


def test_preparation_cadence_and_boundary():
    assert decision("preparing").next_due_at_ms == 5100
    assert decision("preparing", now=895000).work_state == "exhausted"
    assert decision("preparing", now=900000).last_outcome == "preparing"
    assert decision("eligible", active=True).next_due_at_ms == 15100


def test_failed_candidate_exhausts_after_four_attempts():
    for count, delay in enumerate((5000, 10000, 20000)):
        result = decision("unsuccessful", failures=count)
        assert result.next_due_at_ms == 100 + delay
        assert result.consecutive_failures == count + 1
    result = decision("unsuccessful", failures=3)
    assert result.work_state == "exhausted"
    assert result.next_due_at_ms is None
    assert result.consecutive_failures == 4


def test_active_recovery_saturates_and_grace_never_extends():
    initial = decision("unsuccessful", active=True)
    assert initial.first_failure_at_ms == 100
    for now in (1000, 2000, 70000):
        result = decision("unsuccessful", now=now, active=True, failures=4, first_failure=100)
        assert result.next_due_at_ms == now + 30000
        assert result.first_failure_at_ms == 100
        assert result.consecutive_failures == 4
    assert decision("eligible", active=True, failures=4, first_failure=100).first_failure_at_ms is None
    assert decision("preparing", active=True).last_outcome == "invalid"


def test_provider_admission_one_in_flight_rolling_quota_and_cooldown():
    admission = policy().ProviderAdmission()
    assert admission.try_start(0)
    assert not admission.try_start(0)
    admission.finish(0)
    for i in range(1, 30):
        assert admission.try_start(i)
        admission.finish(i)
    assert not admission.try_start(59999)
    assert admission.try_start(60000)
    admission.finish(60000, retry_after=10)
    assert not admission.try_start(69999)
    assert admission.try_start(70000)
    admission.finish(70000)
