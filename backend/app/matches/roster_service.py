"""Project channel roster states without consulting the FACEIT provider."""

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.matches.read_repository import RosterReadRepository
from app.matches.verification_repository import PendingVerification


class RosterStorageError(Exception):
    """The channel snapshot could not be read consistently."""


class RosterService:
    def __init__(self, sessions: sessionmaker[Session]) -> None:
        self._repository = RosterReadRepository(sessions)

    def read(self, channel_id: str, now_ms: int, provider_available: bool = True,
             pending: PendingVerification | None = None) -> dict:
        try:
            return self._repository.snapshot(channel_id, now_ms, provider_available, pending)
        except SQLAlchemyError:
            raise RosterStorageError() from None
