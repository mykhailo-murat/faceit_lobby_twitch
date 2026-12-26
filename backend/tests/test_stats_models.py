from importlib.util import find_spec

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db import Base, enable_sqlite_foreign_keys


def test_snapshot_constraints():
    assert find_spec("app.statistics") is not None
    import app.channels.models  # noqa: F401
    import app.matches.models  # noqa: F401
    from app.statistics.models import PlayerStats

    engine = create_engine("sqlite://")
    enable_sqlite_foreign_keys(engine)
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.execute(text("INSERT INTO matches (faceit_match_id, lifecycle_state, roster_valid, "
                             "requires_recheck) VALUES ('m','ongoing',1,0)"))
        session.execute(text("INSERT INTO match_stats_snapshots (faceit_match_id,generation) VALUES ('m',1)"))
        for player in ("p1", "p2"):
            session.add(PlayerStats(faceit_match_id="m", faceit_player_id=player, nickname=player,
                                    work_state="pending", attempt_count=0))
        session.flush()
        session.execute(text("UPDATE match_stats_players SET team_position=1, player_position=1 "
                             "WHERE faceit_player_id='p1'"))
        with pytest.raises(IntegrityError):
            session.execute(text("UPDATE match_stats_players SET team_position=1, player_position=1 "
                                 "WHERE faceit_player_id='p2'"))
    engine.dispose()
