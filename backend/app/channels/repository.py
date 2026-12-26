from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from threading import Lock

from sqlalchemy import delete
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.channels.models import ChannelLink
from app.statistics.lineup import clear_link


@dataclass(frozen=True)
class SavedProfile:
    player_id: str
    nickname: str
    profile_url: str


class ConfirmedWriteError(Exception):
    """The transaction was rolled back before commit."""


class AmbiguousWriteError(Exception):
    """The repository cannot establish the outcome of a write."""


class ChannelLinkRepository:
    def __init__(self, sessions: sessionmaker[Session]) -> None:
        self._sessions = sessions
        self._write_lock = Lock()

    def get(self, channel_id: str) -> SavedProfile | None:
        with self._sessions() as session:
            row = session.get(ChannelLink, channel_id)
            return self._profile(row)

    @staticmethod
    def _profile(row: ChannelLink | None) -> SavedProfile | None:
        if row is None:
            return None
        return SavedProfile(row.faceit_player_id, row.faceit_nickname, row.faceit_profile_url)

    @contextmanager
    def _mutation(self) -> Iterator[Session]:
        try:
            with self._write_lock, self._sessions() as session:
                try:
                    yield session
                except SQLAlchemyError:
                    session.rollback()
                    raise ConfirmedWriteError() from None
                # A commit or subsequent cleanup error cannot prove that no write occurred.
                session.commit()
        except SQLAlchemyError:
            raise AmbiguousWriteError() from None

    def save(self, channel_id: str, profile: SavedProfile) -> SavedProfile:
        values = {
            "faceit_player_id": profile.player_id,
            "faceit_nickname": profile.nickname,
            "faceit_profile_url": profile.profile_url,
        }
        statement = insert(ChannelLink).values(twitch_channel_id=channel_id, **values)
        statement = statement.on_conflict_do_update(
            index_elements=[ChannelLink.twitch_channel_id], set_=values,
        )
        with self._mutation() as session:
            if session.info.get("statistics"):
                clear_link(session, channel_id, profile.player_id)
            session.execute(statement)
        return profile

    def unlink(self, channel_id: str, expected_player_id: str) -> SavedProfile | None:
        with self._mutation() as session:
            if session.info.get("statistics"):
                current = session.get(ChannelLink, channel_id)
                if current and current.faceit_player_id == expected_player_id:
                    clear_link(session, channel_id)
            session.execute(delete(ChannelLink).where(
                ChannelLink.twitch_channel_id == channel_id,
                ChannelLink.faceit_player_id == expected_player_id,
            ))
            return self._profile(session.get(ChannelLink, channel_id))
