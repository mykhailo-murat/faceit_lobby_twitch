"""Durably accept normalized lifecycle events and coalesce verification work."""

from collections.abc import Iterator
from contextlib import contextmanager
from typing import TYPE_CHECKING

from sqlalchemy import delete, select, text
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.integrations.faceit.match_details import MatchDetails
from app.integrations.faceit.notifications import DISCOVERY_EVENTS, Notification
from app.matches.models import (
    Match,
    MatchCandidatePlayer,
    MatchEventReceipt,
    MatchVerificationWork,
)
from app.matches.observation import decode_observation
from app.matches.precedence import (
    apply_precedence,
    has_unfenced_members,
    stop_if_superseded,
)
from app.matches.verification_policy import BACKOFF_MS
from app.statistics.lineup import discard, freeze, stage
from app.statistics.models import Snapshot

if TYPE_CHECKING:
    from app.matches.verification_repository import PendingVerification

TERMINAL_STATES = ("finished", "cancelled", "aborted")


class MatchWriteFailed(Exception):
    """A write was rolled back before commit."""


class MatchCommitUnknown(Exception):
    """Commit outcome could not be confirmed."""


@contextmanager
def durable_write(sessions: sessionmaker[Session]) -> Iterator[Session]:
    with sessions() as session:
        try:
            session.execute(text("BEGIN IMMEDIATE"))
            yield session
            session.flush()
        except SQLAlchemyError:
            try:
                session.rollback()
            except SQLAlchemyError:
                raise MatchCommitUnknown() from None
            raise MatchWriteFailed() from None
        try:
            session.commit()
        except SQLAlchemyError:
            raise MatchCommitUnknown() from None


def stop_terminal(session: Session, match: Match, work: MatchVerificationWork,
                  state: str, now_ms: int, terminal_outcome: MatchDetails | None = None) -> None:
    already_terminal = match.lifecycle_state in TERMINAL_STATES
    if already_terminal and not work.recovery_pending:
        return
    if (not already_terminal and work.work_state in ("scheduled", "recovering")
            and work.claimed_generation == work.generation
            and work.pending_observation is not None):
        try:
            outcome, _ = decode_observation(work.pending_observation)
        except (ValueError, TypeError, KeyError):
            raise MatchWriteFailed() from None
        terminal_outcome = outcome
    if terminal_outcome is not None and (terminal_outcome.kind == "eligible" or (
            work.recovery_pending and terminal_outcome.kind == "terminal"
            and terminal_outcome.membership_complete and terminal_outcome.started_at is not None)):
        displaced = apply_precedence(session, match.faceit_match_id, terminal_outcome)
        if session.info.get("statistics") and terminal_outcome.kind == "eligible":
            freeze(session, match.faceit_match_id, terminal_outcome, now_ms)
        match.gameplay_started_at = max(match.gameplay_started_at or 0, terminal_outcome.started_at)
        for match_id in displaced:
            stop_if_superseded(session, match_id)
        work.recovery_pending = 0
    if session.info.get("statistics"):
        snapshot = session.get(Snapshot, match.faceit_match_id)
        if snapshot and snapshot.gameplay_started_at is None:
            discard(session, match.faceit_match_id)
    if not already_terminal:
        match.lifecycle_state = state
        match.roster_valid = 0
        match.terminal_observed_at_ms = now_ms
        match.requires_recheck = 0
    work.generation += 1
    work.claimed_generation = None
    work.next_due_at_ms = now_ms + BACKOFF_MS[-1] if work.recovery_pending else None
    work.work_state = "recovering" if work.recovery_pending else "stopped_terminal"
    work.last_outcome = "terminal"
    work.pending_observation = None
    session.execute(delete(MatchCandidatePlayer).where(
        MatchCandidatePlayer.faceit_match_id == match.faceit_match_id,
    ))


def _advanced(event: Notification, prior: list[MatchEventReceipt]) -> bool:
    if not prior:
        return True
    timestamps = [receipt.source_timestamp_ms for receipt in prior
                  if receipt.source_timestamp_ms is not None]
    if event.source_timestamp_ms is not None and timestamps:
        return event.source_timestamp_ms > max(timestamps)
    prior_ranks = [DISCOVERY_EVENTS.index(receipt.event_type) for receipt in prior
                   if receipt.event_type in DISCOVERY_EVENTS]
    return not prior_ranks or DISCOVERY_EVENTS.index(event.event_type) > max(prior_ranks)


class IntakeRepository:
    def __init__(self, sessions: sessionmaker[Session]) -> None:
        self._sessions = sessions

    def accept(self, event: Notification, now_ms: int,
               pending: "PendingVerification | None" = None) -> str:
        with durable_write(self._sessions) as session:
            if session.get(MatchEventReceipt, event.event_key) is not None:
                return "duplicate"

            match = session.get(Match, event.match_id)
            if match is None:
                match = Match(faceit_match_id=event.match_id, lifecycle_state="discovered",
                              roster_valid=0, requires_recheck=0)
                session.add(match)
                session.flush()

            prior = list(session.scalars(select(MatchEventReceipt).where(
                MatchEventReceipt.faceit_match_id == event.match_id,
            )))
            session.add(MatchEventReceipt(
                event_key=event.event_key, faceit_match_id=event.match_id,
                event_type=event.event_type, source_event_id=event.source_event_id,
                source_timestamp_ms=event.source_timestamp_ms, received_at_ms=now_ms,
            ))
            if match.lifecycle_state in TERMINAL_STATES:
                return "accepted"

            work = session.get(MatchVerificationWork, event.match_id)
            if work is None:
                work = MatchVerificationWork(
                    faceit_match_id=event.match_id, work_state="scheduled", generation=0,
                    observation_started_at_ms=now_ms if event.terminal_state is None else None,
                    next_due_at_ms=now_ms, consecutive_failures=0, last_outcome="pending",
                )
                session.add(work)

            if event.terminal_state is not None:
                terminal_outcome = None
                if pending is not None:
                    claim, outcome, _ = pending
                    if (claim.match_id == event.match_id
                            and work.generation == work.claimed_generation == claim.generation
                            and (work.work_state == "scheduled"
                                 or (work.work_state == "recovering" and work.recovery_pending))):
                        terminal_outcome = outcome
                stop_terminal(session, match, work, event.terminal_state, now_ms, terminal_outcome)
                return "accepted"

            advanced = _advanced(event, prior)
            if work.work_state == "stopped_superseded":
                if not advanced or not has_unfenced_members(session, event.match_id):
                    return "accepted"
                # Older versions prematurely stopped an indeterminate equal-start match.
                work.work_state = "exhausted"
            # Complete trusted membership has durable precedence over webhook hints.
            # Legacy work without provenance can still reject obsolete post-verification events.
            if (match.last_eligible_verified_at_ms is None
                    and work.candidate_membership_verified_at_ms is None
                    and (work.last_outcome == "pending" or advanced)):
                for player_id in event.participant_ids:
                    session.execute(insert(MatchCandidatePlayer).values(
                        faceit_match_id=event.match_id, faceit_player_id=player_id,
                    ).on_conflict_do_nothing())

            if (session.info.get("statistics") and event.participant_ids
                    and match.last_eligible_verified_at_ms is None
                    and work.candidate_membership_verified_at_ms is None):
                stage(session, event.match_id, event.participant_ids, now_ms)

            if work.work_state == "exhausted" and advanced:
                work.work_state = "scheduled"
                work.generation += 1
                work.claimed_generation = None
                work.observation_started_at_ms = now_ms
                work.next_due_at_ms = now_ms
                work.consecutive_failures = 0
                work.last_outcome = "pending"
            elif (work.work_state == "scheduled" and work.claimed_generation is None
                  and work.consecutive_failures == 0 and advanced):
                work.next_due_at_ms = min(work.next_due_at_ms, now_ms)
        return "accepted"
