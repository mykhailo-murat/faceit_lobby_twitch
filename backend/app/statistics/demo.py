"""Channel-scoped demo sessions never enter FACEIT match processing."""

from uuid import uuid4

from sqlalchemy import delete

from app.matches.intake_repository import durable_write
from app.statistics.maps import POOL, breakdown
from app.statistics.models import ChannelDemo
from app.statistics.recent import summarize

DURATION_MS = 30 * 60 * 1000
TEAMS = (("Rift", "Nova", "Echo", "Vex", "Onyx"), ("Lyra", "Atlas", "Pico", "Orion", "Flux"))


def active_demo(session, channel, now):
    if not session.info.get("demo"):
        return None
    demo = session.get(ChannelDemo, channel)
    return demo if demo and demo.expires_at_ms > now else None


def configure(sessions, channel, method, now):
    if method == "GET":
        with sessions() as session:
            demo = active_demo(session, channel, now)
            return {"expires_at_ms": demo.expires_at_ms if demo else None}

    with durable_write(sessions) as session:
        if method == "DELETE":
            session.execute(delete(ChannelDemo).where(ChannelDemo.twitch_channel_id == channel))
            return {"expires_at_ms": None}
        session.execute(delete(ChannelDemo).where(ChannelDemo.expires_at_ms <= now))
        demo = active_demo(session, channel, now)
        if demo is None:
            demo = ChannelDemo(twitch_channel_id=channel, token=uuid4().hex, expires_at_ms=now + DURATION_MS)
            session.add(demo)
        return {"expires_at_ms": demo.expires_at_ms}


def sample_card(position, index, start):
    name = TEAMS[position - 1][index]
    seed = (position - 1) * 5 + index
    rows = []
    for game in range(30):
        kills = 12 + (game + seed * 3) % 13
        deaths = 10 + (game + seed) % 9
        rows.append({
            "match_id": str(game), "finished_at": start - game * 3600,
            "map_id": POOL[(game + seed) % len(POOL)][0],
            "result": "W" if (game + seed) % 5 < 3 else "L",
            "kills": kills, "deaths": deaths, "assists": 3 + (game + seed) % 6,
            "kd": kills / deaths, "kr": kills / 24, "adr": 65 + (game + seed) % 27,
        })
    recent, metrics = summarize(rows, True)
    return {
        "faceit_player_id": f"demo-{seed}", "nickname": name, "avatar_url": None,
        "country": "ua", "elo": 1500 + seed * 85, "skill_level": 7 + seed // 3,
        "recent": recent, "metrics": metrics, "maps": breakdown(rows, start, POOL, True),
        "lifetime": {"cs2": 850 + seed * 124, "csgo": None},
    }


def demo_read(demo, selection):
    start = (demo.expires_at_ms - DURATION_MS) // 1000
    context = {"faceit_match_id": "demo", "generation": 1, "link_token": demo.token}
    if selection is None:
        return {
            **context, "state": "published", "demo_expires_at_ms": demo.expires_at_ms,
            "teams": [{"team_position": i, "team_name": name} for i, name in enumerate(("Alpha", "Bravo"), 1)],
        }
    position, expected = selection
    if expected != context:
        return None
    return {
        **context, "team_position": position, "gameplay_started_at": start,
        "linked_faceit_player_id": "demo-0" if position == 1 else None,
        "players": [sample_card(position, index, start) for index in range(5)],
    }
