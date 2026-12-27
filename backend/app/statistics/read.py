import json

from sqlalchemy import select, text

from app.channels.models import ChannelLink
from app.statistics.demo import active_demo, demo_read
from app.statistics.models import PlayerStats, Publication, Snapshot


def read(sessions, channel, selection=None, now=None):
    with sessions() as session:
        session.execute(text("BEGIN"))
        if now is not None and (demo := active_demo(session, channel, now)):
            return demo_read(demo, selection)
        found = session.execute(select(Publication, Snapshot).join(
            ChannelLink, (ChannelLink.twitch_channel_id == Publication.twitch_channel_id)
            & (ChannelLink.faceit_player_id == Publication.faceit_player_id)
        ).join(Snapshot, Snapshot.faceit_match_id == Publication.faceit_match_id).where(
            Publication.twitch_channel_id == channel
        )).one_or_none()
        if found is None:
            return {"state": "absent"} if selection is None else None
        pointer, snapshot = found
        context = {"link_token": pointer.link_token, "faceit_match_id": snapshot.faceit_match_id,
                   "generation": snapshot.generation}
        if snapshot.published_at_ms is None:
            return {"state": "loading", **context} if selection is None else None
        if selection is None:
            return {"state": "published", **context, "teams": [
                {"team_position": i, "team_name": name}
                for i, name in enumerate(json.loads(snapshot.team_names), 1)
            ]}
        position, expected = selection
        if expected != context:
            return None
        rows = session.scalars(select(PlayerStats).where(
            PlayerStats.faceit_match_id == snapshot.faceit_match_id,
            PlayerStats.team_position == position,
        ).order_by(PlayerStats.player_position)).all()
        cards = [{"faceit_player_id": p.faceit_player_id, "nickname": p.nickname,
                  "country": p.country, "avatar_url": p.avatar_url, "elo": p.elo,
                  "skill_level": p.skill_level, **json.loads(p.outcome)} for p in rows]
        linked = pointer.faceit_player_id if any(p.faceit_player_id == pointer.faceit_player_id for p in rows) else None
        return {**context, "team_position": position, "gameplay_started_at": snapshot.gameplay_started_at,
                "linked_faceit_player_id": linked, "players": cards}
