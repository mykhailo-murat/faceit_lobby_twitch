"""Player-specific precedence independent of roster publication."""

from sqlalchemy import select
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.orm import Session

from app.integrations.faceit.match_details import MatchDetails
from app.matches.models import (
    MatchRosterPlayer,
    MatchVerificationWork,
    PlayerMatchSelection,
    SupersededPlayerMatch,
)
from app.statistics.lineup import discard_candidate


def apply_precedence(session: Session, match_id: str, outcome: MatchDetails) -> set[str]:
    started_at = outcome.started_at
    if started_at is None:
        raise ValueError("Eligible match requires a reliable start")
    displaced = set()
    player_ids = (tuple(player.player_id for team in outcome.teams for player in team.players)
                  if outcome.kind == "eligible" else outcome.participant_ids)
    for player_id in player_ids:
        selection = session.get(PlayerMatchSelection, player_id)
        if selection is None:
            session.add(PlayerMatchSelection(
                faceit_player_id=player_id, latest_faceit_match_id=match_id,
                latest_started_at=started_at,
            ))
        elif selection.latest_faceit_match_id == match_id:
            selection.latest_started_at = max(selection.latest_started_at, started_at)
        elif (started_at > selection.latest_started_at
                and session.get(SupersededPlayerMatch, (match_id, player_id)) is None):
            displaced.add(selection.latest_faceit_match_id)
            session.add(SupersededPlayerMatch(
                faceit_match_id=selection.latest_faceit_match_id,
                faceit_player_id=player_id,
            ))
            selection.latest_faceit_match_id = match_id
            selection.latest_started_at = started_at
        elif started_at < selection.latest_started_at:
            session.execute(insert(SupersededPlayerMatch).values(
                faceit_match_id=match_id, faceit_player_id=player_id,
            ).on_conflict_do_nothing())
    return displaced


def has_current_selection(session: Session, match_id: str) -> bool:
    return session.scalar(select(PlayerMatchSelection.faceit_player_id).where(
        PlayerMatchSelection.latest_faceit_match_id == match_id,
    ).limit(1)) is not None


def has_unfenced_members(session: Session, match_id: str) -> bool:
    return session.scalar(select(MatchRosterPlayer.faceit_player_id).where(
        MatchRosterPlayer.faceit_match_id == match_id,
        ~select(SupersededPlayerMatch.faceit_player_id).where(
            SupersededPlayerMatch.faceit_match_id == match_id,
            SupersededPlayerMatch.faceit_player_id == MatchRosterPlayer.faceit_player_id,
        ).exists(),
    ).limit(1)) is not None


def stop_if_superseded(session: Session, match_id: str) -> bool:
    if has_current_selection(session, match_id):
        return False
    work = session.get(MatchVerificationWork, match_id)
    if work is not None and work.recovery_pending:
        # Displacing known members does not establish who the lost observation contained.
        return False
    if work is not None and work.work_state not in ("stopped_terminal", "stopped_superseded"):
        # Without a selection, equal-start members are indeterminate, not obsolete.
        if session.info.get("statistics"):
            discard_candidate(session, match_id)
        work.work_state = "exhausted" if has_unfenced_members(session, match_id) else "stopped_superseded"
        work.generation += 1
        work.claimed_generation = None
        work.next_due_at_ms = None
        work.pending_observation = None
        work.recovery_pending = 0
    return work is not None and work.work_state == "stopped_superseded"
