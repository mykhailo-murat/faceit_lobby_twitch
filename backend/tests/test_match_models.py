from importlib import import_module
from importlib.util import find_spec
from pathlib import Path

from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from sqlalchemy import URL, create_engine

from app.db import Base


def test_match_metadata_matches_migrated_schema(tmp_path: Path) -> None:
    assert find_spec("app.matches.models") is not None, "Match models are not registered"
    import_module("app.channels.models")
    import_module("app.matches.models")
    url = URL.create("sqlite", database=str(tmp_path / "models.sqlite3"))
    config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    config.attributes["database_url"] = url
    command.upgrade(config, "head")
    engine = create_engine(url)
    try:
        with engine.connect() as connection:
            assert compare_metadata(MigrationContext.configure(connection), Base.metadata) == []
    finally:
        engine.dispose()
