from importlib.util import find_spec

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import URL, create_engine, event, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.db import enable_sqlite_foreign_keys
from app.integrations.faceit.notifications import normalize_notification
from app.matches.models import (
    Match,
    MatchCandidatePlayer,
    MatchEventReceipt,
    MatchVerificationWork,
    PlayerMatchSelection,
)


@pytest.fixture
def sessions(tmp_path):
    url = URL.create("sqlite", database=str(tmp_path / "intake.sqlite3"))
    config = Config("backend/alembic.ini")
    config.attributes["database_url"] = url
    command.upgrade(config, "head")
    engine = create_engine(url)
    enable_sqlite_foreign_keys(engine)
    try:
        yield sessionmaker(engine)
    finally:
        engine.dispose()


def repository(sessions):
    assert find_spec("app.matches.intake_repository") is not None, "Durable intake repository missing"
    from app.matches.intake_repository import IntakeRepository
    return IntakeRepository(sessions)


def notification(name="match_object_created", **metadata):
    return normalize_notification({
        "event": name, "payload": {"id": "m", "teams": [{"roster": [{"id": "p"}]}]},
        **metadata,
    })


def test_duplicate_and_later_notification_reopen_only_with_evidence(sessions):
    repo = repository(sessions)
    first = notification(event_id="a")
    assert repo.accept(first, 100) == "accepted"
    assert repo.accept(first, 200) == "duplicate"
    with sessions.begin() as session:
        work = session.get(MatchVerificationWork, "m")
        assert work.observation_started_at_ms == 100
        work.work_state = "exhausted"
        work.next_due_at_ms = None
        work.consecutive_failures = 4
    repo.accept(notification(event_id="b"), 300)
    with sessions() as session:
        assert session.get(MatchVerificationWork, "m").work_state == "exhausted"
    repo.accept(notification("match_status_ready", event_id="c"), 400)
    with sessions() as session:
        work = session.get(MatchVerificationWork, "m")
        assert (work.work_state, work.observation_started_at_ms, work.consecutive_failures) == (
            "scheduled", 400, 0,
        )
        assert len(session.scalars(select(MatchEventReceipt)).all()) == 3


def test_terminal_fences_claim_preserves_high_water_and_drops_hints(sessions):
    repo = repository(sessions)
    repo.accept(notification(), 100)
    with sessions.begin() as session:
        work = session.get(MatchVerificationWork, "m")
        work.generation = work.claimed_generation = 2
        match = session.get(Match, "m")
        match.lifecycle_state = "ongoing"
        match.roster_valid = 1
        match.gameplay_started_at = 42
        session.add(PlayerMatchSelection(faceit_player_id="p", latest_faceit_match_id="m", latest_started_at=42))
    repo.accept(notification("match_status_finished"), 200)
    repo.accept(notification("match_status_ready"), 300)
    with sessions() as session:
        match = session.get(Match, "m")
        assert (match.lifecycle_state, match.roster_valid, match.terminal_observed_at_ms) == ("finished", 0, 200)
        work = session.get(MatchVerificationWork, "m")
        assert (work.work_state, work.generation, work.claimed_generation, work.next_due_at_ms) == (
            "stopped_terminal", 3, None, None,
        )
        assert session.get(PlayerMatchSelection, "p").latest_started_at == 42
        assert session.scalars(select(MatchCandidatePlayer)).all() == []


def test_terminal_only_tombstone_is_durable(sessions):
    repo = repository(sessions)
    repo.accept(notification("match_status_cancelled"), 100)
    repo.accept(notification(), 200)
    with sessions() as session:
        assert session.get(Match, "m").lifecycle_state == "cancelled"
        assert session.get(MatchVerificationWork, "m").work_state == "stopped_terminal"



def test_failed_write_rolls_back_before_ack(sessions):
    from app.matches.intake_repository import MatchWriteFailed

    class FailingSession(Session):
        pass

    @event.listens_for(FailingSession, "before_flush")
    def fail_flush(*_):
        raise SQLAlchemyError("injected flush failure")

    failing_sessions = sessionmaker(sessions.kw["bind"], class_=FailingSession)
    with pytest.raises(MatchWriteFailed):
        repository(failing_sessions).accept(notification(), 100)
    with sessions() as session:
        assert session.get(Match, "m") is None
    assert repository(sessions).accept(notification(), 200) == "accepted"


def test_ambiguous_commit_resolves_by_receipt_on_retry(sessions):
    from app.matches.intake_repository import MatchCommitUnknown

    class CommitUnknownSession(Session):
        def commit(self):
            super().commit()
            raise SQLAlchemyError("injected commit reporting failure")

    failing_sessions = sessionmaker(sessions.kw["bind"], class_=CommitUnknownSession)
    with pytest.raises(MatchCommitUnknown):
        repository(failing_sessions).accept(notification(), 100)
    assert repository(sessions).accept(notification(), 200) == "duplicate"
    with sessions() as session:
        assert session.get(MatchVerificationWork, "m").observation_started_at_ms == 100
