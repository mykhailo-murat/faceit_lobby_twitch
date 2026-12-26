import json
from uuid import uuid4

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.statistics.maps import POOL, POOL_VERSION
from app.statistics.models import PlayerStats, Publication, Snapshot


def discard(session: Session, match_id: str):
    snapshot = session.get(Snapshot, match_id)
    if snapshot is None or session.scalar(select(Publication.twitch_channel_id).where(
        Publication.faceit_match_id == match_id
    ).limit(1)):
        return
    session.execute(delete(PlayerStats).where(PlayerStats.faceit_match_id == match_id))
    session.delete(snapshot)


def discard_candidate(session, match_id):
    snapshot = session.get(Snapshot, match_id)
    if snapshot and snapshot.gameplay_started_at is None:
        discard(session, match_id)


def stage(session, match_id, players, now):
    snapshot = session.get(Snapshot, match_id)
    if snapshot and snapshot.gameplay_started_at is not None:
        return
    if not snapshot:
        snapshot = Snapshot(faceit_match_id=match_id, generation=0)
        session.add(snapshot)
        session.flush()
    existing = {row.faceit_player_id: row for row in session.scalars(
        select(PlayerStats).where(PlayerStats.faceit_match_id == match_id))}
    if set(existing) == set(players):
        return
    snapshot.generation += 1
    for player, row in existing.items():
        if player not in players:
            session.delete(row)
        elif row.work_state == "claimed":
            row.work_state = "pending"
            row.claim_token = row.claim_until_ms = None
    for player in set(players) - set(existing):
        session.add(PlayerStats(faceit_match_id=match_id, faceit_player_id=player, nickname=player,
                                work_state="pending", attempt_count=0, next_due_at_ms=now))


def freeze(session, match_id, outcome, now):
    snapshot = session.get(Snapshot, match_id)
    if snapshot and snapshot.gameplay_started_at is not None:
        return
    if outcome.kind != "eligible" or not outcome.started_at or len(outcome.teams) != 2:
        return
    players = {p.player_id: (i, j, p.nickname) for i, team in enumerate(outcome.teams, 1)
               for j, p in enumerate(team.players, 1)}
    if len(players) != 10 or any(len(team.players) != 5 for team in outcome.teams):
        return
    stage(session, match_id, players, now)
    session.flush()
    snapshot = session.get(Snapshot, match_id)
    snapshot.generation += 1
    snapshot.gameplay_started_at = outcome.started_at
    snapshot.team_names = json.dumps([team.name for team in outcome.teams])
    snapshot.map_pool_version = POOL_VERSION
    snapshot.map_pool = json.dumps(POOL)
    for player_id, positions in players.items():
        row = session.get(PlayerStats, (match_id, player_id))
        row.team_position, row.player_position, row.nickname = positions
        row.work_state = "pending"
        row.attempt_count = 0
        row.claim_token = row.claim_until_ms = None
        row.next_due_at_ms = now
    session.flush()
    from app.channels.models import ChannelLink
    from app.matches.models import PlayerMatchSelection

    old = set()
    for link in session.scalars(select(ChannelLink).join(
        PlayerMatchSelection, ChannelLink.faceit_player_id == PlayerMatchSelection.faceit_player_id
    ).where(PlayerMatchSelection.latest_faceit_match_id == match_id,
            ChannelLink.faceit_player_id.in_(players))):
        pointer = session.get(Publication, link.twitch_channel_id)
        if pointer:
            old.add(pointer.faceit_match_id)
        session.merge(Publication(twitch_channel_id=link.twitch_channel_id, faceit_player_id=link.faceit_player_id,
                                  faceit_match_id=match_id, link_token=uuid4().hex))
    session.flush()
    if not session.scalar(select(Publication.twitch_channel_id).where(Publication.faceit_match_id == match_id)):
        discard(session, match_id)
    for previous in old - {match_id}:
        discard(session, previous)


def clear_link(session, channel_id, player_id=None):
    pointer = session.get(Publication, channel_id)
    if pointer and (player_id is None or pointer.faceit_player_id != player_id):
        session.delete(pointer)
        session.flush()
        discard(session, pointer.faceit_match_id)
