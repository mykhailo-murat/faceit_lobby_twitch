"""Claim durable due work and fence results from stopped or abandoned attempts."""

from dataclasses import dataclass

from sqlalchemy import and_, or_, select, update
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.matches.intake_repository import (
    TERMINAL_STATES,
    MatchWriteFailed,
    durable_write,
)
from app.matches.models import Match, MatchVerificationWork
from app.statistics.lineup import discard_candidate
from app.statistics.models import Snapshot


@dataclass(frozen=True)
class WorkClaim:
    match_id: str
    generation: int
    due_at_ms: int


class WorkRepository:
    def __init__(self, sessions: sessionmaker[Session]) -> None:
        self._sessions = sessions

    def claim_due(self, now_ms: int) -> WorkClaim | None:
        query = select(
            MatchVerificationWork.faceit_match_id, MatchVerificationWork.generation,
            MatchVerificationWork.next_due_at_ms,
        ).where(
            MatchVerificationWork.work_state.in_(("scheduled", "recovering")),
            MatchVerificationWork.claimed_generation.is_(None),
            MatchVerificationWork.next_due_at_ms <= now_ms,
        ).order_by(
            MatchVerificationWork.next_due_at_ms, MatchVerificationWork.faceit_match_id,
        ).limit(1)
        # Idle polling must not contend with channel or webhook writer transactions.
        try:
            with self._sessions() as session:
                if session.execute(query).first() is None:
                    return None
        except SQLAlchemyError:
            raise MatchWriteFailed() from None

        # Re-select under the write transaction to preserve deterministic claim ordering.
        with durable_write(self._sessions) as session:
            due = session.execute(query).one_or_none()
            if due is None:
                return None
            match_id, generation, due_at_ms = due
            changed = session.execute(update(MatchVerificationWork).where(
                MatchVerificationWork.faceit_match_id == match_id,
                MatchVerificationWork.generation == generation,
                MatchVerificationWork.claimed_generation.is_(None),
                MatchVerificationWork.work_state.in_(("scheduled", "recovering")),
                MatchVerificationWork.next_due_at_ms <= now_ms,
            ).values(generation=generation + 1, claimed_generation=generation + 1))
            if changed.rowcount != 1:
                return None
            return WorkClaim(match_id, generation + 1, due_at_ms)

    @staticmethod
    def current_claim(session: Session, claim: WorkClaim) -> MatchVerificationWork | None:
        return session.scalar(select(MatchVerificationWork).join(Match).where(
            MatchVerificationWork.faceit_match_id == claim.match_id,
            MatchVerificationWork.generation == claim.generation,
            MatchVerificationWork.claimed_generation == claim.generation,
            or_(
                and_(MatchVerificationWork.work_state == "scheduled",
                     Match.lifecycle_state.not_in(TERMINAL_STATES)),
                and_(MatchVerificationWork.work_state == "recovering",
                     MatchVerificationWork.recovery_pending == 1),
            ),
        ))

    def release_claim(self, claim: WorkClaim, now_ms: int) -> bool:
        with durable_write(self._sessions) as session:
            work = self.current_claim(session, claim)
            if work is None:
                return False
            work.generation += 1
            work.claimed_generation = None
            work.pending_observation = None
            work.next_due_at_ms = now_ms
            return True

    def recover_startup(self, now_ms: int) -> None:
        with durable_write(self._sessions) as session:
            if session.info.get("statistics"):
                rejected = session.scalars(select(Snapshot.faceit_match_id).join(
                    MatchVerificationWork, MatchVerificationWork.faceit_match_id == Snapshot.faceit_match_id
                ).where(Snapshot.gameplay_started_at.is_(None),
                        MatchVerificationWork.work_state.in_(("exhausted", "stopped_superseded", "stopped_terminal")),
                        MatchVerificationWork.recovery_pending == 0)).all()
                for match_id in rejected:
                    discard_candidate(session, match_id)
            overdue = session.scalars(select(MatchVerificationWork).where(
                or_(
                    and_(MatchVerificationWork.work_state.in_(("scheduled", "recovering")),
                         or_(MatchVerificationWork.claimed_generation.is_not(None),
                             MatchVerificationWork.next_due_at_ms <= now_ms)),
                    and_(MatchVerificationWork.work_state == "exhausted",
                         MatchVerificationWork.recovery_pending == 1),
                ),
            ))
            for work in overdue:
                match = session.get(Match, work.faceit_match_id)
                # Older versions could leave an unknown observation exhausted forever.
                if work.work_state == "exhausted":
                    work.work_state = "recovering"
                    work.next_due_at_ms = now_ms
                if match.lifecycle_state == "ongoing" and match.roster_valid:
                    match.requires_recheck = 1
                if work.claimed_generation is not None and work.pending_observation is None:
                    # Durable observations are replayed by the scheduler first.
                    # An abandoned claim without one has unknown membership.
                    work.recovery_pending = 1
                    work.generation += 1
                    work.claimed_generation = None
                    work.next_due_at_ms = min(work.next_due_at_ms, now_ms)
