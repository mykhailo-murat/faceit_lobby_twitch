from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.channels.models import ChannelLink
from app.db import Base, enable_sqlite_foreign_keys
from app.integrations.faceit.match_details import MatchDetails, RosterPlayer, RosterTeam
from app.matches.models import Match, PlayerMatchSelection
from app.statistics.lineup import freeze
from app.statistics.models import PlayerStats, Publication, Snapshot


def setup_match():
    engine = create_engine("sqlite://")
    enable_sqlite_foreign_keys(engine)
    Base.metadata.create_all(engine)
    sessions = sessionmaker(engine)
    teams = tuple(RosterTeam(str(i), tuple(RosterPlayer(str(i*5+j), str(j)) for j in range(5)))
                  for i in range(2))
    with sessions.begin() as session:
        session.add(Match(faceit_match_id="m", lifecycle_state="ongoing", roster_valid=1, requires_recheck=0))
        session.flush()
        session.add(PlayerMatchSelection(faceit_player_id="0", latest_faceit_match_id="m", latest_started_at=10))
        session.add(ChannelLink(twitch_channel_id="a", faceit_player_id="0",
                                faceit_nickname="name", faceit_profile_url="url"))
        session.flush()
        freeze(session, "m", MatchDetails("eligible", 10, teams), 100)
    return sessions


def test_freeze_first_confirmation():
    sessions = setup_match()
    with sessions.begin() as session:
        token = session.get(Publication, "a").link_token
        freeze(session, "m", MatchDetails("eligible", 11), 200)
        assert session.get(Snapshot, "m").gameplay_started_at == 10
        assert session.get(Publication, "a").link_token == token
        assert session.query(PlayerStats).count() == 10
