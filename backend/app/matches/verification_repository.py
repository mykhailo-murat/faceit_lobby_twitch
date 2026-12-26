"""Apply a verified result only to the durable, current claim's generation."""

import json
from dataclasses import asdict

from sqlalchemy import delete, select
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.integrations.faceit.match_details import MatchDetails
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
)
from app.matches.observation import decode_observation
from app.matches.precedence import (
    apply_precedence,
    has_current_selection,
    stop_if_superseded,
)
from app.matches.verification_policy import (
    BACKOFF_MS,
    OBSERVATION_MS,
    next_verification,
)
from app.matches.work_repository import WorkClaim, WorkRepository
from app.statistics.lineup import discard_candidate, freeze, stage

PendingVerification = tuple[WorkClaim, MatchDetails, int]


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
    for team_position, team in enumerate(outcome.teams, 1):
        for position, player in enumerate(team.players, 1):
            session.add(MatchRosterPlayer(
                faceit_match_id=match_id, faceit_player_id=player.player_id,
                team_position=team_position, player_position=position, nickname=player.nickname,
            ))
    displaced = apply_precedence(session, match_id, outcome)

    if session.info.get("statistics"):
        freeze(session, match_id, outcome, now_ms)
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
                    MatchVerificationWork.work_state.in_(("scheduled", "recovering")),
                    MatchVerificationWork.claimed_generation == MatchVerificationWork.generation,
                    MatchVerificationWork.pending_observation.is_not(None),
                ))
                observations = []
                for work in rows:
                    outcome, observed_at = decode_observation(work.pending_observation)
                    claim = WorkClaim(work.faceit_match_id, work.generation, work.next_due_at_ms)
                    observations.append((claim, outcome, observed_at))
                return observations
        except (SQLAlchemyError, ValueError, TypeError, KeyError):
            raise MatchWriteFailed() from None

    def expire_if_window_elapsed(self, claim: WorkClaim, now_ms: int) -> bool:
        """Return true if the claim must not start a provider request."""
        with durable_write(self._sessions) as session:
            work = WorkRepository.current_claim(session, claim)
            if work is None:
                return True
            start = work.observation_started_at_ms
            if (not has_current_selection(session, claim.match_id) and start is not None
                    and not work.recovery_pending and now_ms >= start + OBSERVATION_MS):
                if session.info.get("statistics"):
                    discard_candidate(session, claim.match_id)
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
            previously_active = (match.last_eligible_verified_at_ms is not None
                                 and has_current_selection(session, claim.match_id))
            emergency = work.work_state == "recovering"

            if match.lifecycle_state in TERMINAL_STATES:
                stop_terminal(session, match, work, match.lifecycle_state, now_ms,
                              outcome if outcome.kind == "terminal" else None)
                return True

            if outcome.kind == "terminal":
                if outcome.reason not in TERMINAL_STATES:
                    raise ValueError("Unsupported terminal result")
                stop_terminal(session, match, work, outcome.reason, now_ms, outcome)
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

            if session.info.get("statistics") and not previously_active and outcome.kind == "preparing":
                if outcome.participant_ids and outcome.membership_complete:
                    stage(session, claim.match_id, outcome.participant_ids, now_ms)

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
            if outcome.kind == "eligible":
                work.recovery_pending = 0
            elif work.recovery_pending and (emergency or decision.work_state == "exhausted"):
                # Normal candidate retries are exhausted. Unresolved recovery is
                # separate, rate-limited work even without another notification.
                work.work_state = "recovering"
                work.next_due_at_ms = now_ms + BACKOFF_MS[-1]

            if work.work_state == "exhausted" and session.info.get("statistics"):
                discard_candidate(session, claim.match_id)
            if outcome.kind == "eligible":
                for match_id in displaced | {claim.match_id}:
                    stop_if_superseded(session, match_id)
            if recovered_at_ms is not None and work.work_state == "scheduled":
                if match.lifecycle_state == "ongoing" and match.roster_valid:
                    match.requires_recheck = 1
                if outcome.kind == "eligible":
                    work.next_due_at_ms = min(work.next_due_at_ms, recovered_at_ms)
            return True
