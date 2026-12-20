from pathlib import Path

import pytest
from sqlalchemy import URL, create_engine, func, select
from sqlalchemy.orm import sessionmaker


@pytest.fixture
def database(tmp_path: Path):
    url = URL.create("sqlite", database=str(tmp_path / "links.sqlite3"))
    engine = create_engine(url)
    from app.channels.models import ChannelLink
    ChannelLink.__table__.create(engine)
    try:
        yield url, sessionmaker(engine)
    finally:
        engine.dispose()


def test_atomic_upserts_refresh_and_isolate(database):
    from app.channels.models import ChannelLink
    from app.channels.repository import ChannelLinkRepository, SavedProfile

    url, sessions = database
    repo = ChannelLinkRepository(sessions)
    assert repo.get("channel-a") is None
    first = SavedProfile("p", "Original", "https://www.faceit.com/en/players/Original")
    refresh = SavedProfile("p", "Renamed", "https://www.faceit.com/en/players/Renamed")
    different = SavedProfile("q", "Other", "https://www.faceit.com/en/players/Other")
    assert repo.save("channel-a", first) == first
    repo.save("channel-b", first)
    assert repo.save("channel-a", refresh) == refresh
    assert repo.get("channel-a") == refresh
    assert repo.save("channel-a", different) == different
    assert repo.get("channel-b") == first
    with sessions() as session:
        assert session.scalar(select(func.count()).select_from(ChannelLink)) == 2
    reopened = create_engine(url)
    try:
        assert ChannelLinkRepository(sessionmaker(reopened)).get("channel-a") == different
    finally:
        reopened.dispose()


def test_unlink_is_conditional_and_idempotent(database):
    from app.channels.repository import ChannelLinkRepository, SavedProfile

    _, sessions = database
    repo = ChannelLinkRepository(sessions)
    old = SavedProfile("p", "Old", "https://www.faceit.com/en/players/Old")
    newer = SavedProfile("q", "New", "https://www.faceit.com/en/players/New")
    repo.save("channel-a", old)
    repo.save("channel-b", old)
    repo.save("channel-a", newer)
    assert repo.unlink("channel-a", "p") == newer
    assert repo.get("channel-a") == newer
    assert repo.unlink("channel-a", "q") is None
    assert repo.unlink("channel-a", "q") is None
    assert repo.get("channel-b") == old
