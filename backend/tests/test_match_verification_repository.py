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
from app.matches.precedence import stop_if_superseded
from app.statistics.models import Snapshot
from app.statistics.work import claim as claim_stats
from app.statistics.work import settle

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
        assert session.get(MatchVerificationWork, "equal").work_state == "exhausted"
    newer = candidate(sessions, "newer", 203)
    assert repo.complete(newer, eligible("newer", 43), 204)
    with sessions() as session:
        assert session.get(PlayerMatchSelection, "p1-0").latest_faceit_match_id == "newer"
    assert not repo.complete(claim, eligible("m", 100), 205)


@pytest.mark.parametrize("legacy_stop", [False, True])
def test_equal_start_reopens_only_on_later_event_and_keeps_candidate_budget(sessions, legacy_stop):
    repo = completion(sessions)
    work = work_repository(sessions)
    intake = repository(sessions)
    repo.complete(candidate(sessions, "m", 100), eligible("m", 42), 100)
    repo.complete(candidate(sessions, "equal", 101), eligible("equal", 42), 101)
    if legacy_stop:
        with sessions.begin() as session:
            row = session.get(MatchVerificationWork, "equal")
            row.work_state = "stopped_superseded"
    assert work.claim_due(102) is None
    later = normalize_notification({"event": "match_status_ready", "payload": {"id": "equal"}})
    intake.accept(later, 102)

    now = 102
    for delay in (5000, 10000, 20000, 0):
        claim = work.claim_due(now)
        while claim is not None and claim.match_id == "m":
            assert repo.complete(claim, eligible("m", 42), now)
            claim = work.claim_due(now)
        assert claim is not None and claim.match_id == "equal"
        assert repo.complete(claim, MatchDetails("unsuccessful"), now)
        now += delay
    with sessions() as session:
        row = session.get(MatchVerificationWork, "equal")
        assert row.work_state == "exhausted" and row.next_due_at_ms is None
        assert session.get(PlayerMatchSelection, "p1-0").latest_faceit_match_id == "m"
    intake.accept(later, now + 1)
    with sessions() as session:
        assert session.get(MatchVerificationWork, "equal").work_state == "exhausted"


def test_fully_fenced_older_and_terminal_candidates_do_not_reopen(sessions):
    repo = completion(sessions)
    intake = repository(sessions)
    work = work_repository(sessions)
    repo.complete(candidate(sessions, "m", 100), eligible("m", 43), 100)
    repo.complete(candidate(sessions, "older", 101), eligible("older", 42), 101)
    old_ready = normalize_notification({"event": "match_status_ready", "payload": {"id": "older"}})
    intake.accept(old_ready, 102)
    assert work.claim_due(102) is None
    repo.complete(candidate(sessions, "equal", 103), eligible("equal", 43), 103)
    terminal = normalize_notification({"event": "match_status_finished", "payload": {"id": "equal"}})
    intake.accept(terminal, 104)
    equal_ready = normalize_notification({"event": "match_status_ready", "payload": {"id": "equal"}})
    intake.accept(equal_ready, 105)
    assert work.claim_due(105) is None
    with sessions() as session:
        assert session.get(MatchVerificationWork, "older").work_state == "stopped_superseded"
        assert session.get(MatchVerificationWork, "equal").work_state == "stopped_terminal"
        assert session.get(PlayerMatchSelection, "p1-0").latest_faceit_match_id == "m"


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


@pytest.mark.parametrize("pending_matches_terminal", [True, False])
def test_terminal_intake_ignores_stale_or_other_match_observation(sessions, pending_matches_terminal):
    repo = completion(sessions)
    original = candidate(sessions, "old", 100)
    assert repo.complete(original, eligible("old", 42), 101)
    claim = candidate(sessions, "m", 102)

    if pending_matches_terminal:
        work = work_repository(sessions)
        assert work.release_claim(claim, 103)
        assert work.claim_due(103).generation != claim.generation
        pending = (claim, eligible("m", 43), 104)
    else:
        other = candidate(sessions, "another", 103)
        pending = (other, eligible("another", 43), 104)

    assert repository(sessions).accept(notification("match_status_finished"), 105, pending) == "accepted"
    with sessions() as session:
        assert session.get(Match, "m").lifecycle_state == "finished"
        assert session.get(MatchVerificationWork, "m").work_state == "stopped_terminal"
        assert session.get(PlayerMatchSelection, "p1-0").latest_faceit_match_id == "old"
        assert session.get(PlayerMatchSelection, "p1-0").latest_started_at == 42
        if not pending_matches_terminal:
            assert session.get(MatchVerificationWork, "another").claimed_generation == other.generation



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


@pytest.mark.parametrize("expire", [True, False])
def test_exhaustion_retires_candidate_and_fences_stats_claim(sessions, expire):
    sessions.configure(info={"statistics": True})
    job = candidate(sessions, "m", 100)
    repo = completion(sessions)
    assert repo.complete(job, MatchDetails("preparing", participant_ids=("p",), membership_complete=True), 101)
    stats = claim_stats(sessions, 101)
    job = work_repository(sessions).claim_due(10100)
    if expire:
        assert repo.expire_if_window_elapsed(job, 1000000)
    else:
        assert repo.complete(job, MatchDetails("unsuccessful"), 1000000)
    with sessions() as session:
        assert session.get(Snapshot, "m") is None
    assert not settle(sessions, stats, 102, progress={})
    assert claim_stats(sessions, 1000001) is None


def test_superseded_candidate_cannot_reacquire_statistics(sessions):
    sessions.configure(info={"statistics": True})
    job = candidate(sessions, "m", 100)
    repo = completion(sessions)
    assert repo.complete(job, MatchDetails("preparing", participant_ids=("p",), membership_complete=True), 101)
    stale = claim_stats(sessions, 101)
    with sessions.begin() as session:
        assert stop_if_superseded(session, "m")
    assert not settle(sessions, stale, 102, progress={})
    assert claim_stats(sessions, 1000001) is None
