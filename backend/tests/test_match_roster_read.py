from importlib.util import find_spec

from test_match_details import details
from test_match_intake_repository import notification, repository
from test_match_intake_repository import sessions as intake_sessions
from test_match_verification_repository import candidate, completion, eligible
from test_match_work_repository import work_repository

from app.channels.models import ChannelLink
from app.integrations.faceit.match_details import MatchDetails, parse_match_details
from app.integrations.faceit.notifications import normalize_notification
from app.matches.models import Match, MatchRosterPlayer

sessions = intake_sessions


def roster_service(sessions):
    assert find_spec("app.matches.roster_service") is not None, "Channel roster snapshot missing"
    from app.matches.roster_service import RosterService
    return RosterService(sessions)


def link(sessions, channel, player):
    with sessions.begin() as session:
        session.merge(ChannelLink(twitch_channel_id=channel, faceit_player_id=player,
                                  faceit_nickname="Fixture", faceit_profile_url="https://faceit.com/players/Fixture"))


def test_exhausted_abandoned_candidate_keeps_bounded_emergency_recovery(sessions):
    link(sessions, "a", "p1-0")
    repo = completion(sessions)
    work = work_repository(sessions)
    roster = roster_service(sessions)
    repo.complete(candidate(sessions, "m", 100), eligible("m", 42), 100)
    abandoned = candidate(sessions, "lost", 101)
    work.recover_startup(102)
    assert not repo.complete(abandoned, eligible("lost", 43), 102)

    # Run four ordinary unsuccessful attempts; keep unrelated active work fresh.
    now = 102
    for delay in (5000, 10000, 20000, 30000):
        while (claim := work.claim_due(now)) is not None:
            result = MatchDetails("unsuccessful") if claim.match_id == "lost" else eligible("m", 42)
            assert repo.complete(claim, result, now)
        assert roster.read("a", now)["roster"] is None
        now += delay

    # No new webhook is delivered. Retry is available at the recovery cadence.
    work.recover_startup(now - 1)
    while (claim := work.claim_due(now - 1)) is not None:
        assert claim.match_id == "m"
        assert repo.complete(claim, eligible("m", 42), now - 1)
    claim = work.claim_due(now)
    assert claim is not None and claim.match_id == "lost"
    assert repo.complete(claim, eligible("lost", 43), now)
    assert roster.read("a", now)["roster"]["faceit_match_id"] == "lost"


def test_abandoned_recovery_does_not_hide_player_with_permanent_candidate_fence(sessions):
    link(sessions, "a", "p1-0")
    link(sessions, "b", "p2-0")
    repo = completion(sessions)
    work = work_repository(sessions)
    roster = roster_service(sessions)
    repo.complete(candidate(sessions, "m", 100), eligible("m", 43), 100)
    older = details(match_id="uncertain", started_at=42)
    older["teams"]["faction1"]["roster"] = [
        {"player_id": f"unique-{i}", "nickname": f"Unique {i}"} for i in range(5)
    ]
    repo.complete(candidate(sessions, "uncertain", 101), parse_match_details(older, "uncertain"), 101)

    # Candidate cannot reclaim player B because its identity is permanently fenced.
    # Nothing establishes whether a lost later observation includes player A.
    assert repo.complete(work.claim_due(15100), eligible("m", 43), 15100)
    abandoned = work.claim_due(15101)
    assert abandoned.match_id == "uncertain"
    work.recover_startup(15102)
    assert roster.read("a", 15102)["roster"] is None
    assert roster.read("b", 15102)["state"] == "available"
    assert roster.read("b", 15102)["roster"]["faceit_match_id"] == "m"

    # A second restart does not erase the proof that B is unaffected.
    work.recover_startup(15103)
    assert roster.read("a", 15103)["roster"] is None
    assert roster.read("b", 15103)["roster"]["faceit_match_id"] == "m"


def test_incomplete_recovery_response_cannot_restore_old_selection(sessions):
    link(sessions, "a", "p1-0")
    repo = completion(sessions)
    work = work_repository(sessions)
    roster = roster_service(sessions)
    repo.complete(candidate(sessions, "m", 100), eligible("m", 42), 100)
    candidate(sessions, "lost", 101)
    work.recover_startup(102)

    incomplete = parse_match_details(details(match_id="lost", teams=None), "lost")
    assert incomplete.kind == "contradictory" and not incomplete.membership_complete
    assert repo.complete(work.claim_due(102), incomplete, 102)
    assert roster.read("a", 102)["roster"] is None

    work.recover_startup(103)
    preparing = parse_match_details(details(match_id="lost", status="READY", teams=None), "lost")
    assert repo.complete(work.claim_due(5102), preparing, 5102)
    assert roster.read("a", 5102)["roster"] is None
    assert repo.complete(work.claim_due(10102), eligible("lost", 43), 10102)
    assert roster.read("a", 10102)["roster"]["faceit_match_id"] == "lost"


def test_terminal_without_membership_keeps_unknown_precedence_until_evidence(sessions):
    link(sessions, "a", "p1-0")
    link(sessions, "b", "p2-0")
    repo = completion(sessions)
    work = work_repository(sessions)
    roster = roster_service(sessions)
    repo.complete(candidate(sessions, "m", 100), eligible("m", 42), 100)
    candidate(sessions, "lost", 101)
    work.recover_startup(102)
    terminal = normalize_notification({"event": "match_status_finished", "payload": {"id": "lost"}})
    repository(sessions).accept(terminal, 103)
    assert roster.read("a", 103)["roster"] is None
    assert roster.read("b", 103)["roster"] is None

    # Recovery remains read-only for the terminal match; current old match is refreshed normally.
    assert repo.complete(work.claim_due(15100), eligible("m", 42), 15100)
    assert repo.complete(work.claim_due(30100), eligible("m", 42), 30100)
    work.recover_startup(30101)
    claim = work.claim_due(30103)
    assert claim.match_id == "lost"
    insufficient = parse_match_details(details(match_id="lost", status="FINISHED", teams=None), "lost")
    assert repo.complete(claim, insufficient, 30103)
    assert roster.read("a", 30103)["roster"] is None

    assert repo.complete(work.claim_due(45100), eligible("m", 42), 45100)
    assert repo.complete(work.claim_due(60100), eligible("m", 42), 60100)
    claim = work.claim_due(60103)
    assert claim.match_id == "lost"
    terminal_details = details(match_id="lost", status="FINISHED", started_at=43)
    terminal_details["teams"]["faction2"]["roster"] = [
        {"player_id": f"other-{i}", "nickname": f"Other {i}"} for i in range(5)
    ]
    assert repo.complete(claim, parse_match_details(terminal_details, "lost"), 60103)
    assert roster.read("a", 60103)["roster"] is None
    assert roster.read("b", 60103)["roster"]["faceit_match_id"] == "m"
    with sessions() as session:
        match = session.get(Match, "lost")
        assert match.lifecycle_state == "finished" and not match.roster_valid


def test_shared_canonical_roster_is_scoped_to_current_link(sessions):
    roster = roster_service(sessions)
    assert roster.read("a", 99)["state"] == "unconfigured"
    for channel, player in (("a", "p1-0"), ("b", "p2-0"), ("c", "unrelated"), ("d", "p1-0")):
        link(sessions, channel, player)
    assert roster.read("a", 100)["state"] == "no_match"
    claim = candidate(sessions, "m", 100)
    completion(sessions).complete(claim, eligible("m", 42), 101)
    a = roster.read("a", 102)
    b = roster.read("b", 102)
    assert a["state"] == b["state"] == "available"
    assert a["roster"]["teams"] == b["roster"]["teams"]
    assert a["roster"]["linked_faceit_player_id"] == "p1-0"
    assert b["roster"]["linked_faceit_player_id"] == "p2-0"
    assert roster.read("d", 102) == a
    assert roster.read("c", 102)["roster"] is None
    link(sessions, "a", "unrelated")
    assert roster.read("a", 103)["roster"] is None
    assert roster.read("d", 103)["roster"] is not None


def test_exact_grace_boundary_and_restart_guard(sessions):
    link(sessions, "a", "p1-0")
    roster = roster_service(sessions)
    claim = candidate(sessions, "m", 100)
    repo = completion(sessions)
    repo.complete(claim, eligible("m", 42), 101)
    work = work_repository(sessions)
    claim = work.claim_due(15101)
    repo.complete(claim, MatchDetails("unsuccessful"), 15102)
    assert roster.read("a", 15102)["grace_remaining_ms"] == 60000
    assert roster.read("a", 15102)["grace_started_at_ms"] == 15102
    assert roster.read("a", 75101)["grace_started_at_ms"] == 15102
    assert roster.read("a", 75101)["grace_remaining_ms"] == 1
    expired = roster.read("a", 75102)
    assert expired == {"state": "temporarily_unavailable", "roster": None, "grace_remaining_ms": None}
    work.recover_startup(20000)
    assert roster.read("a", 20000)["roster"] is not None
    work.recover_startup(20102)
    assert roster.read("a", 20102)["roster"] is None


def test_candidates_never_disclose_roster_and_terminal_clears(sessions):
    link(sessions, "a", "p")
    link(sessions, "b", "other")
    roster = roster_service(sessions)
    repository(sessions).accept(notification(), 100)
    assert roster.read("a", 100)["state"] == "preparing"
    assert roster.read("b", 100)["state"] == "no_match"
    assert roster.read("a", 100)["roster"] is None
    claim = work_repository(sessions).claim_due(100)
    completion(sessions).complete(claim, MatchDetails("unsuccessful"), 101)
    assert roster.read("a", 101)["state"] == "temporarily_unavailable"
    repository(sessions).accept(notification("match_status_finished"), 102)
    assert roster.read("a", 102)["state"] == "no_match"
    assert roster.read("b", 102, provider_available=False)["state"] == "temporarily_unavailable"


def test_authoritative_invalidation_never_returns_cached_partial_data(sessions):
    link(sessions, "a", "p1-0")
    claim = candidate(sessions, "m", 100)
    repo = completion(sessions)
    repo.complete(claim, eligible("m", 42), 101)
    claim = work_repository(sessions).claim_due(15101)
    repo.complete(claim, MatchDetails("contradictory"), 15102)
    assert roster_service(sessions).read("a", 15103) == {
        "state": "invalid_roster", "roster": None, "grace_remaining_ms": None,
    }
    with sessions.begin() as session:
        match = session.get(Match, "m")
        match.roster_valid = 1
        match.requires_recheck = 1
    assert roster_service(sessions).read("a", 15103)["roster"] is None



def test_snapshot_fails_closed_on_partial_roster_and_unlink(sessions):
    link(sessions, "a", "p1-0")
    claim = candidate(sessions, "m", 100)
    completion(sessions).complete(claim, eligible("m", 42), 101)
    roster = roster_service(sessions)
    with sessions.begin() as session:
        session.delete(session.get(MatchRosterPlayer, ("m", "p2-0")))
    assert roster.read("a", 102)["state"] == "invalid_roster"
    assert roster.read("a", 102)["roster"] is None
    with sessions.begin() as session:
        session.delete(session.get(ChannelLink, "a"))
    assert roster.read("a", 103)["state"] == "unconfigured"


def test_incomplete_initial_roster_exhausts_to_unavailable_and_reopens(sessions):
    link(sessions, "a", "p1-0")
    roster = roster_service(sessions)
    repo = completion(sessions)
    work = work_repository(sessions)
    claim = candidate(sessions, "m", 100)
    data = details(match_id="m")
    del data["teams"]["faction1"]["roster"][0]["nickname"]
    incomplete = parse_match_details(data, "m")
    now = 100
    for delay in (5_000, 10_000, 20_000, None):
        assert repo.complete(claim, incomplete, now)
        assert roster.read("a", now)["roster"] is None
        if delay is not None:
            now += delay
            claim = work.claim_due(now)
            assert claim is not None
    assert work.claim_due(now + 30_000) is None
    assert roster.read("a", now)["state"] == "temporarily_unavailable"
    repository(sessions).accept(notification("match_status_ready", event_id="later"), now + 1)
    assert repo.complete(work.claim_due(now + 1), eligible("m", 42), now + 2)
    assert roster.read("a", now + 2)["state"] == "available"


def test_incomplete_candidate_window_expiry_remains_unavailable(sessions):
    link(sessions, "a", "p1-0")
    repo = completion(sessions)
    work = work_repository(sessions)
    claim = candidate(sessions, "m", 100)
    data = details(match_id="m")
    del data["teams"]["faction1"]["roster"][0]["nickname"]
    assert repo.complete(claim, parse_match_details(data, "m"), 100)
    claim = work.claim_due(900100)
    assert repo.expire_if_window_elapsed(claim, 900100)
    assert roster_service(sessions).read("a", 900100)["state"] == "temporarily_unavailable"


def test_late_webhook_cannot_restore_disproven_candidate_membership(sessions):
    link(sessions, "actual", "p1-0")
    link(sessions, "unrelated", "p")
    repo = repository(sessions)
    repo.accept(notification(event_id="first", timestamp="2026-12-20T00:00:01Z"), 100)
    claim = work_repository(sessions).claim_due(100)
    verified = parse_match_details(details(match_id="m", status="READY"), "m")
    assert completion(sessions).complete(claim, verified, 101)
    assert roster_service(sessions).read("unrelated", 101)["state"] == "no_match"
    assert roster_service(sessions).read("actual", 101)["state"] == "preparing"

    # Reconstruct the repository using the same durable database as on restart.
    repo = repository(sessions)
    late = notification(event_id="old", timestamp="2026-12-20T00:00:00Z")
    assert repo.accept(late, 102) == "accepted"
    assert roster_service(sessions).read("unrelated", 102)["state"] == "no_match"
    later = notification("match_status_ready", event_id="later", timestamp="2026-12-20T00:00:02Z")
    repo.accept(later, 103)
    assert roster_service(sessions).read("unrelated", 103)["state"] == "no_match"
    assert roster_service(sessions).read("actual", 103)["state"] == "preparing"

    # A genuinely new complete provider response can establish changed membership.
    data = details(match_id="m", status="READY")
    data["teams"]["faction1"]["roster"][0]["player_id"] = "p"
    claim = work_repository(sessions).claim_due(103)
    assert completion(sessions).complete(claim, parse_match_details(data, "m"), 104)
    assert roster_service(sessions).read("unrelated", 104)["state"] == "preparing"
    assert roster_service(sessions).read("actual", 104)["state"] == "no_match"


def test_pending_observation_uses_first_failure_and_ignores_obsolete_generation(sessions):
    link(sessions, "a", "p1-0")
    repo = completion(sessions)
    work = work_repository(sessions)
    roster = roster_service(sessions)
    initial = candidate(sessions, "m", 100)
    repo.complete(initial, eligible("m", 42), 101)
    first = work.claim_due(15101)
    repo.complete(first, MatchDetails("unsuccessful"), 15102)
    second = work.claim_due(20102)
    pending = (second, MatchDetails("unsuccessful"), 20103)
    grace = roster.read("a", 20104, pending=pending)
    assert grace["grace_started_at_ms"] == 15102
    assert grace["grace_remaining_ms"] == 54998
    assert roster.read("a", 75102, pending=pending)["roster"] is None
    repo.complete(second, MatchDetails("unsuccessful"), 20103)
    recovery = work.claim_due(30103)
    repo.complete(recovery, eligible("m", 42), 30104)
    assert roster.read("a", 30105, pending=pending)["state"] == "available"


def test_pending_eligible_supersession_hides_old_roster_until_commit(sessions):
    link(sessions, "a", "p1-0")
    link(sessions, "b", "p2-0")
    repo = completion(sessions)
    first = candidate(sessions, "m", 100)
    repo.complete(first, eligible("m", 42), 101)
    newer = candidate(sessions, "new", 102)
    data = details(match_id="new", started_at=43)
    data["teams"]["faction2"]["roster"] = [
        {"player_id": f"new-{i}", "nickname": f"New {i}"} for i in range(5)
    ]
    result = parse_match_details(data, "new")
    pending = (newer, result, 103)
    roster = roster_service(sessions)
    assert roster.read("a", 103, pending=pending)["roster"] is None
    assert roster.read("b", 103, pending=pending)["state"] == "available"
    repo.complete(newer, result, 103)
    assert roster.read("a", 104, pending=pending)["roster"]["faceit_match_id"] == "new"
    old = work_repository(sessions).claim_due(15101)
    old_pending = (old, eligible("m", 44), 15102)
    assert roster.read("a", 15102, pending=old_pending)["roster"]["faceit_match_id"] == "new"
