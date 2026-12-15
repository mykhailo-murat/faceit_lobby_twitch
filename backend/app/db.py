from os import getenv

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Shared metadata for application models and migrations."""


def get_database_url() -> str:
    return getenv("FACEIT_LOBBY_DATABASE_URL", "sqlite:///faceit_lobby.sqlite3")
