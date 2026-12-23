"""Player-specific precedence independent of roster publication."""

from sqlalchemy import select
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.orm import Session

from app.integrations.faceit.match_details import MatchDetails
from app.matches.models import (
    MatchVerificationWork,
    PlayerMatchSelection,
    SupersededPlayerMatch,
)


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


def stop_if_superseded(session: Session, match_id: str) -> bool:
    if session.scalar(select(PlayerMatchSelection.faceit_player_id).where(
        PlayerMatchSelection.latest_faceit_match_id == match_id,
    ).limit(1)) is not None:
        return False
    work = session.get(MatchVerificationWork, match_id)
    if work is not None and work.recovery_pending:
        # Displacing known members does not establish who the lost observation contained.
        return False
    if work is not None and work.work_state not in ("stopped_terminal", "stopped_superseded"):
        work.work_state = "stopped_superseded"
        work.generation += 1
        work.claimed_generation = None
        work.next_due_at_ms = None
        work.pending_observation = None
        work.recovery_pending = 0
    return True
