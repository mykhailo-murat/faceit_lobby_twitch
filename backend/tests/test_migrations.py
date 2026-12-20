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
        assert MigrationContext.configure(session.connection()).get_current_revision() == "0002"
        assert session.execute(text("SELECT count(*) FROM channel_links")).scalar_one() == 0
