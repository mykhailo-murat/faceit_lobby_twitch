from concurrent.futures import ThreadPoolExecutor
from importlib.util import find_spec

from sqlalchemy import event
from test_match_intake_repository import notification, repository
from test_match_intake_repository import sessions as intake_sessions

from app.matches.models import Match, MatchVerificationWork

sessions = intake_sessions


def work_repository(sessions):
    assert find_spec("app.matches.work_repository") is not None, "Due work repository missing"
    from app.matches.work_repository import WorkRepository
    return WorkRepository(sessions)


def test_claim_is_committed_and_only_one_contender_wins(sessions):
    repository(sessions).accept(notification(), 100)
    work = work_repository(sessions)
    assert work.claim_due(99) is None
    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(lambda _: work.claim_due(100), range(2)))
    claims = [claim for claim in results if claim is not None]
    assert len(claims) == 1
    with sessions() as session:
        row = session.get(MatchVerificationWork, "m")
        assert row.generation == row.claimed_generation == claims[0].generation
        assert work.current_claim(session, claims[0]) is not None


def test_terminal_fences_completion(sessions):
    repo = repository(sessions)
    repo.accept(notification(), 100)
    work = work_repository(sessions)
    claim = work.claim_due(100)
    repo.accept(notification("match_status_finished"), 101)
    with sessions() as session:
        assert work.current_claim(session, claim) is None
    assert not work.release_claim(claim, 110)


def test_recovery_fences_abandoned_and_preserves_failure_deadline(sessions):
    repository(sessions).accept(notification(), 100)
    work = work_repository(sessions)
    old = work.claim_due(100)
    with sessions.begin() as session:
        match = session.get(Match, "m")
        match.lifecycle_state = "ongoing"
        match.roster_valid = 1
        match.first_failure_at_ms = 20
        match.last_eligible_verified_at_ms = 19
    work.recover_startup(200)
    with sessions() as session:
        match = session.get(Match, "m")
        assert match.requires_recheck == 1
        assert match.first_failure_at_ms == 20
        assert work.current_claim(session, old) is None
    new = work.claim_due(200)
    assert new.generation > old.generation


def test_overdue_unclaimed_active_is_hidden_but_fresh_active_is_not(sessions):
    repository(sessions).accept(notification(), 100)
    work = work_repository(sessions)
    with sessions.begin() as session:
        match = session.get(Match, "m")
        match.lifecycle_state = "ongoing"
        match.roster_valid = 1
        match.last_eligible_verified_at_ms = 10
    work.recover_startup(99)
    with sessions() as session:
        assert session.get(Match, "m").requires_recheck == 0
    work.recover_startup(100)
    with sessions() as session:
        assert session.get(Match, "m").requires_recheck == 1


def test_startup_resumes_legacy_exhausted_unknown_observation(sessions):
    repository(sessions).accept(notification(), 100)
    work = work_repository(sessions)
    with sessions.begin() as session:
        row = session.get(MatchVerificationWork, "m")
        row.work_state = "exhausted"
        row.next_due_at_ms = None
        row.last_outcome = "unavailable"
        row.consecutive_failures = 4
        row.recovery_pending = 1
    work.recover_startup(200)
    claim = work.claim_due(200)
    assert claim is not None and claim.match_id == "m"


def test_idle_claim_does_not_acquire_sqlite_writer_lock(sessions):
    repository(sessions).accept(notification(), 100)
    work = work_repository(sessions)
    with sessions() as session:
        engine = session.get_bind()
    statements = []

    def record(_connection, _cursor, statement, *_args):
        statements.append(statement)

    event.listen(engine, "before_cursor_execute", record)
    try:
        assert work.claim_due(99) is None
        assert "BEGIN IMMEDIATE" not in statements
        assert work.claim_due(100) is not None
        assert "BEGIN IMMEDIATE" in statements
    finally:
        event.remove(engine, "before_cursor_execute", record)
