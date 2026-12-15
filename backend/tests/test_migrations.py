from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from fastapi.testclient import TestClient
from sqlalchemy import URL, create_engine

from app.main import create_app


def test_sqlite_migration_cycle(tmp_path: Path) -> None:
    database_url = URL.create("sqlite", database=str(tmp_path / "scaffold.sqlite3"))
    config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    config.attributes["database_url"] = database_url

    engine = create_engine(database_url)
    try:
        command.upgrade(config, "head")
        with engine.connect() as connection:
            assert MigrationContext.configure(connection).get_current_revision() == "0001"

        command.downgrade(config, "base")
        with engine.connect() as connection:
            assert MigrationContext.configure(connection).get_current_revision() is None
    finally:
        engine.dispose()

    command.upgrade(config, "head")
    app = create_app(database_url)
    with TestClient(app) as client, app.state.session_factory() as session:
        assert client.get("/health").status_code == 200
        assert MigrationContext.configure(session.connection()).get_current_revision() == "0001"
