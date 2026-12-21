from importlib.util import find_spec

import pytest
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker
from test_match_details import details
from test_match_intake_repository import notification, repository
from test_match_intake_repository import sessions as intake_sessions
from test_match_work_repository import work_repository

from app.integrations.faceit.match_details import MatchDetails, parse_match_details
from app.integrations.faceit.notifications import normalize_notification
from app.matches.models import (
    Match,
    MatchCandidatePlayer,
    MatchRosterPlayer,
    MatchVerificationWork,
    PlayerMatchSelection,
)

sessions = intake_sessions


def completion(sessions):
    assert find_spec("app.matches.verification_repository") is not None, "Verification completion missing"
    from app.matches.verification_repository import VerificationRepository
    return VerificationRepository(sessions)


def candidate(sessions, match_id, now):
    repository(sessions).accept(normalize_notification({
        "event": "match_object_created", "payload": {"id": match_id},
    }), now)
    return work_repository(sessions).claim_due(now)


def eligible(match_id, start):
    return parse_match_details(details(match_id=match_id, started_at=start), match_id)


def test_complete_eligible_and_fixed_grace(sessions):
    claim = candidate(sessions, "m", 100)
    repo = completion(sessions)
    assert repo.complete(claim, eligible("m", 42), 101)
    with sessions() as session:
        match = session.get(Match, "m")
        assert (match.lifecycle_state, match.roster_valid) == ("ongoing", 1)
        assert len(session.scalars(select(MatchRosterPlayer)).all()) == 10
        assert session.get(PlayerMatchSelection, "p1-0").latest_started_at == 42
    work = work_repository(sessions)
    claim = work.claim_due(15101)
    assert repo.complete(claim, MatchDetails("unsuccessful"), 15102)
    claim = work.claim_due(20102)
    assert repo.complete(claim, MatchDetails("unsuccessful"), 20103)
    with sessions() as session:
        assert session.get(Match, "m").first_failure_at_ms == 15102
        assert session.get(Match, "m").roster_valid == 1
    claim = work.claim_due(30103)
    assert repo.complete(claim, eligible("m", 42), 30104)
    with sessions() as session:
        assert session.get(Match, "m").first_failure_at_ms is None


def test_terminal_fences_and_equal_start_cannot_replace(sessions):
    repo = completion(sessions)
    claim = candidate(sessions, "m", 100)
    repo.complete(claim, eligible("m", 42), 101)
    repository(sessions).accept(notification("match_status_finished"), 200)
    equal = candidate(sessions, "equal", 201)
    repo.complete(equal, eligible("equal", 42), 202)
    with sessions() as session:
        assert session.get(PlayerMatchSelection, "p1-0").latest_faceit_match_id == "m"
        assert session.get(MatchVerificationWork, "equal").work_state == "stopped_superseded"
    newer = candidate(sessions, "newer", 203)
    assert repo.complete(newer, eligible("newer", 43), 204)
    with sessions() as session:
        assert session.get(PlayerMatchSelection, "p1-0").latest_faceit_match_id == "newer"
    assert not repo.complete(claim, eligible("m", 100), 205)


def test_complete_membership_removal_and_trustworthy_contradiction(sessions):
    repo = completion(sessions)
    claim = candidate(sessions, "m", 100)
    repo.complete(claim, eligible("m", 42), 101)
    work = work_repository(sessions)
    claim = work.claim_due(15101)
    data = details(match_id="m")
    data["teams"]["faction1"]["roster"][0] = {"player_id": "replacement", "nickname": "Replacement"}
    repo.complete(claim, parse_match_details(data, "m"), 15102)
    with sessions() as session:
        assert session.get(MatchRosterPlayer, ("m", "p1-0")) is None
        assert session.get(PlayerMatchSelection, "p1-0").latest_faceit_match_id == "m"
        assert session.get(Match, "m").roster_valid == 1
    claim = work.claim_due(30102)
    repo.complete(claim, MatchDetails("preparing"), 30103)
    with sessions() as session:
        assert session.get(Match, "m").roster_valid == 0
        assert session.get(Match, "m").first_failure_at_ms is None
        assert len(session.scalars(select(MatchRosterPlayer)).all()) == 10
    claim = work.claim_due(45103)
    repo.complete(claim, eligible("m", 41), 45104)
    with sessions() as session:
        assert session.get(PlayerMatchSelection, "p1-0").latest_started_at == 42
        assert session.get(Match, "m").roster_valid == 1


def test_in_flight_terminal_wins_and_no_partial_roster(sessions):
    repo = completion(sessions)
    claim = candidate(sessions, "m", 100)
    repository(sessions).accept(notification("match_status_aborted"), 101)
    assert not repo.complete(claim, eligible("m", 42), 102)
    with sessions() as session:
        assert session.get(Match, "m").lifecycle_state == "aborted"
        assert session.scalars(select(MatchRosterPlayer)).all() == []



def test_partial_supersession_preserves_other_players_and_stops_old_claim_only_when_full(sessions):
    repo = completion(sessions)
    original = candidate(sessions, "m", 100)
    repo.complete(original, eligible("m", 42), 101)
    second = candidate(sessions, "newer", 102)
    data = details(match_id="newer", started_at=43)
    data["teams"]["faction2"]["roster"] = [
        {"player_id": f"new-{i}", "nickname": f"New {i}"} for i in range(5)
    ]
    repo.complete(second, parse_match_details(data, "newer"), 103)
    with sessions() as session:
        assert session.get(PlayerMatchSelection, "p1-0").latest_faceit_match_id == "newer"
        assert session.get(PlayerMatchSelection, "p2-0").latest_faceit_match_id == "m"
        assert session.get(MatchVerificationWork, "m").work_state == "scheduled"


def test_ambiguous_completion_commit_cannot_be_replayed(sessions):
    from app.matches.intake_repository import MatchCommitUnknown
    from app.matches.verification_repository import VerificationRepository

    claim = candidate(sessions, "m", 100)

    class CommitUnknownSession(Session):
        def commit(self):
            super().commit()
            raise SQLAlchemyError("injected commit reporting failure")

    uncertain = VerificationRepository(sessionmaker(sessions.kw["bind"], class_=CommitUnknownSession))
    with pytest.raises(MatchCommitUnknown):
        uncertain.complete(claim, eligible("m", 42), 101)
    assert not completion(sessions).complete(claim, eligible("m", 43), 102)
    with sessions() as session:
        assert session.get(PlayerMatchSelection, "p1-0").latest_started_at == 42


def test_candidate_observation_deadline_expires_without_provider_attempt(sessions):
    repo = completion(sessions)
    claim = candidate(sessions, "m", 100)
    assert repo.expire_if_window_elapsed(claim, 900100)
    assert not repo.complete(claim, eligible("m", 42), 900101)
    with sessions() as session:
        assert session.get(MatchVerificationWork, "m").work_state == "exhausted"



def test_trusted_pregame_membership_reconciles_candidate_hints(sessions):
    repository(sessions).accept(notification(), 100)
    claim = work_repository(sessions).claim_due(100)
    result = parse_match_details(details(match_id="m", status="READY"), "m")
    assert completion(sessions).complete(claim, result, 101)
    with sessions() as session:
        assert session.get(MatchCandidatePlayer, ("m", "p")) is None
        assert session.get(MatchCandidatePlayer, ("m", "p1-0")) is not None
        assert session.get(Match, "m").roster_valid == 0
