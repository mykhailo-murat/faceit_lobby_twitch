"""Apply a verified result only to the durable, current claim's generation."""

import json
from dataclasses import asdict

from sqlalchemy import delete, select
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.integrations.faceit.match_details import MatchDetails, RosterPlayer, RosterTeam
from app.matches.intake_repository import (
    TERMINAL_STATES,
    MatchWriteFailed,
    durable_write,
    stop_terminal,
)
from app.matches.models import (
    Match,
    MatchCandidatePlayer,
    MatchRosterPlayer,
    MatchTeam,
    MatchVerificationWork,
    PlayerMatchSelection,
    SupersededPlayerMatch,
)
from app.matches.verification_policy import OBSERVATION_MS, next_verification
from app.matches.work_repository import WorkClaim, WorkRepository

PendingVerification = tuple[WorkClaim, MatchDetails, int]


def _stop_if_superseded(session: Session, match_id: str) -> bool:
    if session.scalar(select(PlayerMatchSelection.faceit_player_id).where(
        PlayerMatchSelection.latest_faceit_match_id == match_id,
    ).limit(1)) is not None:
        return False
    work = session.get(MatchVerificationWork, match_id)
    if work is not None and work.work_state not in ("stopped_terminal", "stopped_superseded"):
        work.work_state = "stopped_superseded"
        work.generation += 1
        work.claimed_generation = None
        work.next_due_at_ms = None
        work.pending_observation = None
        work.recovery_pending = 0
    return True


def _replace_roster(session: Session, match: Match, outcome: MatchDetails, now_ms: int) -> set[str]:
    match_id = match.faceit_match_id
    started_at = outcome.started_at
    if started_at is None:
        raise ValueError("Eligible match requires a reliable start")

    session.execute(delete(MatchRosterPlayer).where(MatchRosterPlayer.faceit_match_id == match_id))
    session.execute(delete(MatchTeam).where(MatchTeam.faceit_match_id == match_id))
    session.execute(delete(MatchCandidatePlayer).where(MatchCandidatePlayer.faceit_match_id == match_id))
    session.add_all([
        MatchTeam(faceit_match_id=match_id, team_position=position, team_name=team.name)
        for position, team in enumerate(outcome.teams, 1)
    ])
    session.flush()
    displaced = set()
    for team_position, team in enumerate(outcome.teams, 1):
        for position, player in enumerate(team.players, 1):
            session.add(MatchRosterPlayer(
                faceit_match_id=match_id, faceit_player_id=player.player_id,
                team_position=team_position, player_position=position, nickname=player.nickname,
            ))
            selection = session.get(PlayerMatchSelection, player.player_id)
            if selection is None:
                session.add(PlayerMatchSelection(
                    faceit_player_id=player.player_id, latest_faceit_match_id=match_id,
                    latest_started_at=started_at,
                ))
            elif selection.latest_faceit_match_id == match_id:
                selection.latest_started_at = max(selection.latest_started_at, started_at)
            elif (started_at > selection.latest_started_at
                    and session.get(SupersededPlayerMatch, (match_id, player.player_id)) is None):
                displaced.add(selection.latest_faceit_match_id)
                session.add(SupersededPlayerMatch(
                    faceit_match_id=selection.latest_faceit_match_id,
                    faceit_player_id=player.player_id,
                ))
                selection.latest_faceit_match_id = match_id
                selection.latest_started_at = started_at
            elif started_at < selection.latest_started_at:
                # A reliably older identity stays obsolete even when discovered late.
                session.execute(insert(SupersededPlayerMatch).values(
                    faceit_match_id=match_id, faceit_player_id=player.player_id,
                ).on_conflict_do_nothing())

    match.lifecycle_state = "ongoing"
    match.gameplay_started_at = max(match.gameplay_started_at or 0, started_at)
    match.roster_valid = 1
    match.last_eligible_verified_at_ms = now_ms
    match.requires_recheck = 0
    return displaced


class VerificationRepository:
    def __init__(self, sessions: sessionmaker[Session]) -> None:
        self._sessions = sessions

    def record_observation(self, claim: WorkClaim, outcome: MatchDetails, observed_at: int) -> bool:
        """Make an immutable provider observation recoverable before publishing it."""
        with durable_write(self._sessions) as session:
            work = WorkRepository.current_claim(session, claim)
            if work is None:
                return False
            if work.pending_observation is None:
                work.pending_observation = json.dumps({
                    "observed_at": observed_at, "outcome": asdict(outcome),
                })
            return True

    def pending_observations(self) -> list[PendingVerification]:
        """Read only still-current journal entries; stale generations cannot be replayed."""
        try:
            with self._sessions() as session:
                rows = session.scalars(select(MatchVerificationWork).where(
                    MatchVerificationWork.work_state == "scheduled",
                    MatchVerificationWork.claimed_generation == MatchVerificationWork.generation,
                    MatchVerificationWork.pending_observation.is_not(None),
                ))
                observations = []
                for work in rows:
                    saved = json.loads(work.pending_observation)
                    outcome = saved["outcome"]
                    outcome["teams"] = tuple(RosterTeam(
                        team["name"], tuple(RosterPlayer(**player) for player in team["players"]),
                    ) for team in outcome["teams"])
                    outcome["participant_ids"] = tuple(outcome["participant_ids"])
                    claim = WorkClaim(work.faceit_match_id, work.generation, work.next_due_at_ms)
                    observations.append((claim, MatchDetails(**outcome), saved["observed_at"]))
                return observations
        except (SQLAlchemyError, ValueError, TypeError, KeyError):
            raise MatchWriteFailed() from None

    def expire_if_window_elapsed(self, claim: WorkClaim, now_ms: int) -> bool:
        """Return true if the claim must not start a provider request."""
        with durable_write(self._sessions) as session:
            work = WorkRepository.current_claim(session, claim)
            if work is None:
                return True
            match = session.get(Match, claim.match_id)
            start = work.observation_started_at_ms
            if (match.last_eligible_verified_at_ms is None and start is not None
                    and not work.recovery_pending and now_ms >= start + OBSERVATION_MS):
                work.work_state = "exhausted"
                if work.last_outcome == "invalid":
                    work.last_outcome = "unavailable"
                work.claimed_generation = None
                work.next_due_at_ms = None
                return True
            return False

    def complete(self, claim: WorkClaim, outcome: MatchDetails, now_ms: int,
                 recovered_at_ms: int | None = None) -> bool:
        with durable_write(self._sessions) as session:
            work = WorkRepository.current_claim(session, claim)
            if work is None:
                return False
            match = session.get(Match, claim.match_id)
            previously_active = match.last_eligible_verified_at_ms is not None

            if outcome.kind == "terminal":
                if outcome.reason not in TERMINAL_STATES:
                    raise ValueError("Unsupported terminal result")
                stop_terminal(session, match, work, outcome.reason, now_ms)
                return True

            displaced = set()
            if outcome.kind == "eligible":
                displaced = _replace_roster(session, match, outcome, now_ms)
            elif outcome.kind in ("contradictory", "preparing"):
                match.roster_valid = 0
                if outcome.kind == "preparing":
                    match.lifecycle_state = "preparing"

            if outcome.kind != "eligible" and not previously_active:
                if outcome.membership_complete:
                    work.candidate_membership_verified_at_ms = now_ms
                    session.execute(delete(MatchCandidatePlayer).where(
                        MatchCandidatePlayer.faceit_match_id == claim.match_id,
                    ))
                for player_id in outcome.participant_ids:
                    session.execute(insert(MatchCandidatePlayer).values(
                        faceit_match_id=claim.match_id, faceit_player_id=player_id,
                    ).on_conflict_do_nothing())

            decision = next_verification(
                outcome.kind, now_ms=now_ms,
                observation_started_at_ms=work.observation_started_at_ms,
                previously_active=previously_active,
                consecutive_failures=work.consecutive_failures,
                first_failure_at_ms=match.first_failure_at_ms,
            )
            match.first_failure_at_ms = decision.first_failure_at_ms
            work.work_state = decision.work_state
            work.next_due_at_ms = decision.next_due_at_ms
            work.consecutive_failures = decision.consecutive_failures
            work.last_outcome = decision.last_outcome
            work.claimed_generation = None
            work.pending_observation = None
            if outcome.kind != "unsuccessful":
                work.recovery_pending = 0

            if outcome.kind == "eligible":
                for match_id in displaced | {claim.match_id}:
                    _stop_if_superseded(session, match_id)
            if recovered_at_ms is not None and work.work_state == "scheduled":
                if match.lifecycle_state == "ongoing" and match.roster_valid:
                    match.requires_recheck = 1
                if outcome.kind == "eligible":
                    work.next_due_at_ms = min(work.next_due_at_ms, recovered_at_ms)
            return True
