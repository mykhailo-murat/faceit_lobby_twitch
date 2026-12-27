from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from fastapi.testclient import TestClient
from sqlalchemy import URL, create_engine, inspect, text
from sqlalchemy.exc import IntegrityError

from app.main import create_app


def test_sqlite_migration_cycle(tmp_path: Path) -> None:
    database_url = URL.create("sqlite", database=str(tmp_path / "scaffold.sqlite3"))
    config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    config.attributes["database_url"] = database_url

    engine = create_engine(database_url)
    try:
        command.upgrade(config, "0001")
        assert "channel_links" not in inspect(engine).get_table_names()
        command.upgrade(config, "head")
        columns = inspect(engine).get_columns("channel_links")
        assert [c["name"] for c in columns] == [
            "twitch_channel_id", "faceit_player_id", "faceit_nickname", "faceit_profile_url",
        ]
        assert all(str(c["type"]) == "TEXT" and not c["nullable"] for c in columns)
        assert inspect(engine).get_pk_constraint("channel_links")["constrained_columns"] == [
            "twitch_channel_id",
        ]
        with engine.begin() as connection:
            connection.execute(text("INSERT INTO channel_links VALUES ('a','p','Name','url')"))
            connection.execute(text("INSERT INTO channel_links VALUES ('b','p','Name','url')"))
        for values in ["('a','q','Other','url')", "(NULL,'p','Name','url')",
                       "('c',NULL,'Name','url')", "('c','p',NULL,'url')", "('c','p','Name',NULL)"]:
            with pytest.raises(IntegrityError), engine.begin() as connection:
                connection.execute(text(f"INSERT INTO channel_links VALUES {values}"))

        command.downgrade(config, "0001")
        assert "channel_links" not in inspect(engine).get_table_names()
        command.downgrade(config, "base")
        with engine.connect() as connection:
            assert MigrationContext.configure(connection).get_current_revision() is None
    finally:
        engine.dispose()

    command.upgrade(config, "head")
    app = create_app(database_url)
    with TestClient(app) as client, app.state.session_factory() as session:
        assert client.get("/health").status_code == 200
        assert MigrationContext.configure(session.connection()).get_current_revision() == "0013"
        assert session.execute(text("SELECT count(*) FROM channel_links")).scalar_one() == 0


def test_match_migrations_preserve_links_and_enforce_foreign_keys(tmp_path: Path) -> None:
    url = URL.create("sqlite", database=str(tmp_path / "matches.sqlite3"))
    config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    config.attributes["database_url"] = url
    command.upgrade(config, "0002")
    engine = create_engine(url)
    match_tables = {
        "matches", "match_teams", "match_roster_players", "player_match_selections",
        "match_event_receipts", "match_verification_work", "match_candidate_players",
        "superseded_player_matches",
    }
    try:
        with engine.begin() as connection:
            connection.execute(text("INSERT INTO channel_links VALUES ('a','p','Name','url')"))
        command.upgrade(config, "head")
        assert match_tables <= set(inspect(engine).get_table_names())
        app = create_app(url)
        with TestClient(app), app.state.session_factory() as session:
            assert session.execute(text("PRAGMA foreign_keys")).scalar_one() == 1
            with pytest.raises(IntegrityError):
                session.execute(text("INSERT INTO match_candidate_players VALUES ('missing','p')"))
        with engine.begin() as connection:
            connection.execute(text("INSERT INTO matches VALUES ('m','preparing',NULL,0,NULL,NULL,NULL,0)"))
            connection.execute(text("INSERT INTO match_candidate_players VALUES ('m','p')"))
        command.downgrade(config, "0002")
        assert not match_tables & set(inspect(engine).get_table_names())
        command.upgrade(config, "head")
        assert match_tables <= set(inspect(engine).get_table_names())
        with engine.connect() as connection:
            assert connection.execute(text("SELECT * FROM channel_links")).one() == (
                "a", "p", "Name", "url",
            )
    finally:
        engine.dispose()

def test_membership_provenance_upgrade_downgrade_preserves_existing_work(tmp_path: Path) -> None:
    url = URL.create("sqlite", database=str(tmp_path / "membership.sqlite3"))
    config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    config.attributes["database_url"] = url
    command.upgrade(config, "0005")
    engine = create_engine(url)
    try:
        with engine.begin() as connection:
            connection.execute(text("INSERT INTO matches VALUES ('m','preparing',NULL,0,NULL,NULL,NULL,0)"))
            connection.execute(text("INSERT INTO match_verification_work VALUES ('m','scheduled',1,NULL,100,5000,0,'preparing')"))
            connection.execute(text("INSERT INTO match_candidate_players VALUES ('m','p')"))
        command.upgrade(config, "0006")
        with engine.begin() as connection:
            assert connection.execute(text("SELECT candidate_membership_verified_at_ms FROM match_verification_work")).scalar_one() is None
            connection.execute(text("UPDATE match_verification_work SET candidate_membership_verified_at_ms=101"))
        command.downgrade(config, "0005")
        assert "candidate_membership_verified_at_ms" not in {column["name"] for column in inspect(engine).get_columns("match_verification_work")}
        with engine.connect() as connection:
            assert connection.execute(text("SELECT generation,last_outcome FROM match_verification_work")).one() == (1, "preparing")
            assert connection.execute(text("SELECT * FROM match_candidate_players")).one() == ("m", "p")
        command.upgrade(config, "head")
        with engine.connect() as connection:
            assert connection.execute(text("SELECT candidate_membership_verified_at_ms FROM match_verification_work")).scalar_one() is None
    finally:
        engine.dispose()

def test_superseded_player_fences_backfill_and_downgrade(tmp_path: Path) -> None:
    url = URL.create("sqlite", database=str(tmp_path / "fences.sqlite3"))
    config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    config.attributes["database_url"] = url
    command.upgrade(config, "0006")
    engine = create_engine(url)
    try:
        with engine.begin() as connection:
            connection.execute(text("""
                INSERT INTO matches VALUES
                ('old','ongoing',42,1,100,NULL,NULL,0),
                ('new','ongoing',43,1,101,NULL,NULL,0)
            """))
            connection.execute(text("INSERT INTO match_teams VALUES ('old',1,NULL),('new',1,NULL)"))
            connection.execute(text("""
                INSERT INTO match_roster_players VALUES
                ('old','shared',1,1,'Shared'),('old','remaining',1,2,'Remaining'),
                ('new','shared',1,1,'Shared')
            """))
            connection.execute(text("""
                INSERT INTO player_match_selections VALUES
                ('shared','new',43),('remaining','old',42)
            """))
        command.upgrade(config, "head")
        with engine.connect() as connection:
            assert connection.execute(text("SELECT * FROM superseded_player_matches")).all() == [
                ("old", "shared")
            ]
        command.downgrade(config, "0006")
        assert "superseded_player_matches" not in inspect(engine).get_table_names()
        with engine.connect() as connection:
            assert connection.execute(text("SELECT count(*) FROM player_match_selections")).scalar_one() == 2
        command.upgrade(config, "head")
        with engine.connect() as connection:
            assert connection.execute(text("SELECT * FROM superseded_player_matches")).all() == [
                ("old", "shared")
            ]
    finally:
        engine.dispose()


@pytest.mark.parametrize("revision, existing_fence", [("0006", False), ("0007", False), ("0007", True)])
def test_backfill_only_older_memberships_and_keep_existing_fences(
    tmp_path: Path, revision: str, existing_fence: bool,
) -> None:
    url = URL.create("sqlite", database=str(tmp_path / "late-fences.sqlite3"))
    config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    config.attributes["database_url"] = url
    command.upgrade(config, revision)
    engine = create_engine(url)
    try:
        with engine.begin() as connection:
            connection.execute(text("""
                INSERT INTO matches VALUES
                ('old','ongoing',42,1,100,NULL,NULL,0),
                ('equal','ongoing',43,1,100,NULL,NULL,0),
                ('unknown','ready',NULL,0,100,NULL,NULL,0),
                ('new','ongoing',43,1,101,NULL,NULL,0)
            """))
            connection.execute(text("""
                INSERT INTO match_teams VALUES ('old',1,NULL),('equal',1,NULL),('unknown',1,NULL),('new',1,NULL)
            """))
            connection.execute(text("""
                INSERT INTO match_roster_players VALUES
                ('old','shared',1,1,'Shared'),('old','remaining',1,2,'Remaining'),
                ('equal','shared',1,1,'Shared'),('unknown','shared',1,1,'Shared'),
                ('new','shared',1,1,'Shared')
            """))
            connection.execute(text("""
                INSERT INTO player_match_selections VALUES
                ('shared','new',43),('remaining','old',42)
            """))
            if existing_fence:
                connection.execute(text("INSERT INTO superseded_player_matches VALUES ('equal','shared')"))

        expected = {("old", "shared")}
        if existing_fence:
            expected.add(("equal", "shared"))
        for cycle in ("upgrade", "reapply"):
            if cycle == "reapply":
                command.downgrade(config, revision)
            command.upgrade(config, "head")
            with engine.connect() as connection:
                fences = connection.execute(text("SELECT * FROM superseded_player_matches")).all()
                assert set(fences) == expected
    finally:
        engine.dispose()


def test_pending_observation_migration_preserves_existing_claims(tmp_path: Path) -> None:
    url = URL.create("sqlite", database=str(tmp_path / "observations.sqlite3"))
    config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    config.attributes["database_url"] = url
    command.upgrade(config, "0008")
    engine = create_engine(url)
    try:
        with engine.begin() as connection:
            connection.execute(text("INSERT INTO matches VALUES ('m','preparing',NULL,0,NULL,NULL,NULL,0)"))
            connection.execute(text("INSERT INTO match_verification_work VALUES ('m','scheduled',1,1,100,100,0,'pending',NULL)"))
        command.upgrade(config, "head")
        with engine.begin() as connection:
            assert connection.execute(text("SELECT generation,claimed_generation,pending_observation,recovery_pending FROM match_verification_work")).one() == (1, 1, None, 0)
            connection.execute(text("UPDATE match_verification_work SET pending_observation='{}', recovery_pending=1"))
        command.downgrade(config, "0008")
        assert {"pending_observation", "recovery_pending"}.isdisjoint(column["name"] for column in inspect(engine).get_columns("match_verification_work"))
        command.upgrade(config, "head")
        with engine.connect() as connection:
            assert connection.execute(text("SELECT generation,claimed_generation,pending_observation,recovery_pending FROM match_verification_work")).one() == (1, 1, None, 0)
    finally:
        engine.dispose()


def test_stats_migrations_preserve_links(tmp_path: Path) -> None:
    url = URL.create("sqlite", database=str(tmp_path / "stats.sqlite3"))
    config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    config.attributes["database_url"] = url
    command.upgrade(config, "0009")
    engine = create_engine(url)
    with engine.begin() as connection:
        connection.execute(text("INSERT INTO channel_links VALUES ('a','p','Player','url')"))
    original = set(inspect(engine).get_table_names())
    for _ in range(2):
        command.upgrade(config, "head")
        schema = inspect(engine)
        assert set(schema.get_table_names()) - original == {
            "match_stats_snapshots", "match_stats_players", "channel_stats_publications", "channel_demos",
        }
        assert {i["name"] for i in schema.get_indexes("match_stats_players")} == {
            "ix_match_stats_players_due", "ix_match_stats_players_lease",
        }
        assert len(schema.get_foreign_keys("channel_stats_publications")) == 2
        assert len(schema.get_foreign_keys("match_stats_players")) == 1
        assert len(schema.get_foreign_keys("match_stats_snapshots")) == 1
        before = set(schema.get_table_names())
        command.downgrade(config, "0012")
        assert set(inspect(engine).get_table_names()) == before - {"channel_demos"}
        command.downgrade(config, "0009")
        assert set(inspect(engine).get_table_names()) == original
        with engine.connect() as connection:
            assert connection.execute(text("SELECT faceit_player_id FROM channel_links")).scalar_one() == "p"
    engine.dispose()
