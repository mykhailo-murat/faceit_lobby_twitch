"""Read an effective Twitch channel's roster within a single SQLite snapshot."""

from sqlalchemy import or_, select, text
from sqlalchemy.orm import Session, sessionmaker

from app.channels.models import ChannelLink
from app.integrations.faceit.match_details import valid_text
from app.matches.intake_repository import TERMINAL_STATES
from app.matches.models import (
    Match,
    MatchCandidatePlayer,
    MatchRosterPlayer,
    MatchTeam,
    MatchVerificationWork,
    PlayerMatchSelection,
    SupersededPlayerMatch,
)
from app.matches.verification_policy import GRACE_MS
from app.matches.verification_repository import PendingVerification
from app.matches.work_repository import WorkRepository


def hidden(state: str) -> dict:
    return {"state": state, "roster": None, "grace_remaining_ms": None}


def _complete_roster(session: Session, match_id: str, player_id: str) -> dict | None:
    teams = session.scalars(select(MatchTeam).where(
        MatchTeam.faceit_match_id == match_id,
    ).order_by(MatchTeam.team_position).limit(3)).all()
    if [team.team_position for team in teams] != [1, 2]:
        return None
    players = session.scalars(select(MatchRosterPlayer).where(
        MatchRosterPlayer.faceit_match_id == match_id,
    ).order_by(MatchRosterPlayer.team_position, MatchRosterPlayer.player_position).limit(11)).all()
    seen = {player.faceit_player_id for player in players}
    if len(players) != 10 or len(seen) != 10 or player_id not in seen:
        return None
    if not all(valid_text(player.faceit_player_id) and valid_text(player.nickname) for player in players):
        return None
    result = []
    for team in teams:
        members = [p for p in players if p.team_position == team.team_position]
        if [p.player_position for p in members] != [1, 2, 3, 4, 5]:
            return None
        result.append({
            "team_position": team.team_position, "team_name": team.team_name,
            "players": [{"faceit_player_id": p.faceit_player_id, "nickname": p.nickname}
                        for p in members],
        })
    return {"faceit_match_id": match_id, "linked_faceit_player_id": player_id, "teams": result}


def _candidate_state(session: Session, player_id: str, selection: PlayerMatchSelection | None) -> str:
    query = select(MatchVerificationWork).join(
        MatchCandidatePlayer,
        MatchCandidatePlayer.faceit_match_id == MatchVerificationWork.faceit_match_id,
    ).join(Match, Match.faceit_match_id == MatchVerificationWork.faceit_match_id).where(
        MatchCandidatePlayer.faceit_player_id == player_id,
        Match.lifecycle_state.not_in(TERMINAL_STATES),
        MatchVerificationWork.work_state.in_(("scheduled", "exhausted", "recovering")),
        or_(MatchVerificationWork.last_outcome.in_(("invalid", "unavailable")),
            MatchVerificationWork.work_state.in_(("scheduled", "recovering"))),
    )
    if selection is not None:
        query = query.where(
            ~select(SupersededPlayerMatch.faceit_match_id).where(
                SupersededPlayerMatch.faceit_match_id == Match.faceit_match_id,
                SupersededPlayerMatch.faceit_player_id == player_id,
            ).exists(),
            or_(
                Match.faceit_match_id == selection.latest_faceit_match_id,
                Match.gameplay_started_at.is_(None),
                Match.gameplay_started_at > selection.latest_started_at,
            ),
        )
    work = session.scalar(query.order_by(
        MatchVerificationWork.observation_started_at_ms.desc(),
        MatchVerificationWork.faceit_match_id,
    ).limit(1))
    if work is None:
        return "no_match"
    if work.last_outcome == "invalid":
        # Older persisted exhausted candidates used the invalid outcome.
        return "temporarily_unavailable" if work.work_state == "exhausted" else "invalid_roster"
    if work.last_outcome == "unavailable":
        return "temporarily_unavailable"
    return "preparing"


class RosterReadRepository:
    def __init__(self, sessions: sessionmaker[Session]) -> None:
        self._sessions = sessions

    def snapshot(self, channel_id: str, now_ms: int, provider_available: bool,
                 pending: PendingVerification | None = None) -> dict:
        with self._sessions() as session:
            session.execute(text("BEGIN"))
            link = session.get(ChannelLink, channel_id)
            if link is None:
                return hidden("unconfigured")
            player_id = link.faceit_player_id
            selection = session.get(PlayerMatchSelection, player_id)
            if selection is not None:
                match = session.get(Match, selection.latest_faceit_match_id)
                if match is not None and match.lifecycle_state not in TERMINAL_STATES:
                    # An abandoned unrecorded observation may have displaced this
                    # player. A permanent identity fence proves it cannot do so.
                    if session.scalar(select(MatchVerificationWork.faceit_match_id).where(
                        MatchVerificationWork.recovery_pending == 1,
                        ~select(SupersededPlayerMatch.faceit_match_id).where(
                            SupersededPlayerMatch.faceit_match_id == MatchVerificationWork.faceit_match_id,
                            SupersededPlayerMatch.faceit_player_id == player_id,
                        ).exists(),
                    ).limit(1)) is not None:
                        return hidden("temporarily_unavailable")
                    first_failure = match.first_failure_at_ms
                    if pending is not None:
                        claim, result, observed_at = pending
                        member = any(player.player_id == player_id
                                     for team in result.teams for player in team.players)
                        # Reconcile against the same snapshot as the channel link and roster.
                        # A completed, terminal or abandoned generation cannot affect reads.
                        if (claim.match_id == match.faceit_match_id
                                and WorkRepository.current_claim(session, claim) is not None):
                            if result.kind == "terminal":
                                return hidden(_candidate_state(session, player_id, selection))
                            if result.kind in ("contradictory", "preparing"):
                                return hidden("invalid_roster")
                            if result.kind == "eligible" and not member:
                                return hidden("invalid_roster")
                            if result.kind == "unsuccessful" and first_failure is None:
                                first_failure = observed_at
                        elif (claim.match_id != match.faceit_match_id
                              and result.kind == "eligible" and member
                              and result.started_at is not None
                              and result.started_at > selection.latest_started_at
                              and session.get(SupersededPlayerMatch, (claim.match_id, player_id)) is None
                              and WorkRepository.current_claim(session, claim) is not None):
                            return hidden("temporarily_unavailable")
                    if match.requires_recheck:
                        return hidden("temporarily_unavailable")
                    if not match.roster_valid or match.lifecycle_state != "ongoing":
                        return hidden("invalid_roster")
                    if match.gameplay_started_at is None or match.gameplay_started_at <= 0:
                        return hidden("invalid_roster")
                    if session.get(MatchRosterPlayer, (match.faceit_match_id, player_id)) is None:
                        return hidden("invalid_roster")

                    remaining = None
                    if first_failure is not None:
                        remaining = min(GRACE_MS, first_failure + GRACE_MS - now_ms)
                        if remaining <= 0:
                            return hidden("temporarily_unavailable")
                    elif not provider_available:
                        return hidden("temporarily_unavailable")
                    roster = _complete_roster(session, match.faceit_match_id, player_id)
                    if roster is None:
                        return hidden("invalid_roster")
                    if remaining is None:
                        return {"state": "available", "roster": roster, "grace_remaining_ms": None}
                    return {
                        "state": "temporarily_unavailable", "roster": roster,
                        "grace_remaining_ms": remaining,
                        "grace_started_at_ms": first_failure,
                    }

            state = _candidate_state(session, player_id, selection)
            if state == "no_match" and not provider_available:
                state = "temporarily_unavailable"
            return hidden(state)
