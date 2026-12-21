from os import getenv

from sqlalchemy import Engine, event
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Shared metadata for application models and migrations."""


def get_database_url() -> str:
    return getenv("FACEIT_LOBBY_DATABASE_URL", "sqlite:///faceit_lobby.sqlite3")



def enable_sqlite_foreign_keys(engine: Engine) -> None:
    if engine.dialect.name == "sqlite":
        @event.listens_for(engine, "connect")
        def set_foreign_keys(connection, _record) -> None:
            cursor = connection.cursor()
            try:
                cursor.execute("PRAGMA foreign_keys=ON")
            finally:
                cursor.close()


def configure_sqlite_journal(engine: Engine) -> None:
    """Keep SQLite readers independent of short durable writer transactions."""
    if engine.dialect.name == "sqlite" and engine.url.database not in (None, "", ":memory:"):
        with engine.connect() as connection:
            connection.exec_driver_sql("PRAGMA journal_mode=WAL")