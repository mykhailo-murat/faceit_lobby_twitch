import asyncio

import pytest
from sqlalchemy import URL, create_engine
from sqlalchemy.orm import sessionmaker

from app.channels.models import ChannelLink
from app.channels.rate_limit import VerificationQuota
from app.channels.repository import ChannelLinkRepository, SavedProfile
from app.channels.selection import PreviewProofs
from app.integrations.faceit.client import ProviderError, VerifiedProfile


class Profiles:
    def __init__(self):
        self.calls = []
        self.result = VerifiedProfile("p", "Canonical", "https://www.faceit.com/en/players/Canonical", True)

    async def lookup(self, nickname):
        self.calls.append(("nickname", nickname))
        if isinstance(self.result, Exception):
            raise self.result
        return self.result

    async def revalidate(self, player_id):
        self.calls.append(("id", player_id))
        if isinstance(self.result, Exception):
            raise self.result
        return self.result


@pytest.fixture
def resources(tmp_path):
    engine = create_engine(URL.create("sqlite", database=str(tmp_path / "links.db")))
    ChannelLink.__table__.create(engine)
    repo = ChannelLinkRepository(sessionmaker(engine))
    prior = SavedProfile("old", "Old", "https://www.faceit.com/en/players/Old")
    repo.save("a", prior)
    provider = Profiles()
    proofs = PreviewProofs(b"fixture-preview-secret-for-tests!")
    quota = VerificationQuota()
    try:
        yield repo, prior, provider, proofs, quota
    finally:
        engine.dispose()


def test_lookup_only_issues_proof_for_current_eligible_profile(resources):
    from app.channels.service import ChannelLinkService

    repo, prior, provider, proofs, quota = resources
    service = ChannelLinkService(provider, proofs, quota, repo)
    result = asyncio.run(service.preview("a", "  Canonical  "))
    assert provider.calls == [("nickname", "Canonical")]
    assert result.profile == provider.result
    proofs.verify(result.proof.token, "a", "p")
    assert repo.get("a") == prior
    provider.result = VerifiedProfile("p", "Canonical", provider.result.profile_url, False)
    assert asyncio.run(service.preview("a", "Canonical")).proof is None
    assert repo.get("a") == prior


def test_empty_and_provider_failure_do_not_write(resources):
    from app.channels.service import ChannelLinkService, ChannelServiceError

    repo, prior, provider, proofs, quota = resources
    service = ChannelLinkService(provider, proofs, quota, repo)
    with pytest.raises(ChannelServiceError, match="invalid_nickname"):
        asyncio.run(service.preview("a", "  "))
    assert provider.calls == []
    provider.result = ProviderError("provider_unavailable")
    with pytest.raises(ProviderError, match="provider_unavailable"):
        asyncio.run(service.preview("a", "Canonical"))
    assert repo.get("a") == prior


def test_confirmation_revalidates_exact_id_and_commits(resources):
    from app.channels.service import ChannelLinkService

    repo, _, provider, proofs, quota = resources
    service = ChannelLinkService(provider, proofs, quota, repo)
    selection = asyncio.run(service.preview("a", "Canonical"))
    saved = asyncio.run(service.confirm("a", "p", selection.proof.token))
    assert saved == repo.get("a")
    assert provider.calls == [("nickname", "Canonical"), ("id", "p")]
    provider.result = VerifiedProfile("p", "Renamed", "https://www.faceit.com/en/players/Renamed", True)
    assert asyncio.run(service.confirm("a", "p", selection.proof.token)).nickname == "Renamed"
    assert repo.get("a").nickname == "Renamed"


@pytest.mark.parametrize("result", [
    VerifiedProfile("p", "Name", "https://www.faceit.com/en/players/Name", False),
    VerifiedProfile("wrong", "Name", "https://www.faceit.com/en/players/Name", True),
    ProviderError("provider_unavailable"),
])
def test_failed_revalidation_preserves_saved_state(resources, result):
    from app.channels.selection import SelectionError
    from app.channels.service import ChannelLinkService, ChannelServiceError

    repo, prior, provider, proofs, quota = resources
    service = ChannelLinkService(provider, proofs, quota, repo)
    with pytest.raises(SelectionError):
        asyncio.run(service.confirm("a", "p", "invalid-proof"))
    assert provider.calls == []
    proof = proofs.issue("a", "p")
    provider.result = result
    with pytest.raises((ProviderError, ChannelServiceError)):
        asyncio.run(service.confirm("a", "p", proof.token))
    assert repo.get("a") == prior


def test_read_and_conditional_unlink_without_provider(resources):
    from app.channels.service import ChannelLinkService

    repo, prior, provider, proofs, quota = resources
    service = ChannelLinkService(provider, proofs, quota, repo)
    assert asyncio.run(service.read("a")) == prior
    assert asyncio.run(service.read("missing")) is None
    assert asyncio.run(service.unlink("a", "different")) == prior
    assert asyncio.run(service.unlink("a", "old")) is None
    assert asyncio.run(service.read("a")) is None
    assert provider.calls == []


def test_confirmed_storage_failures_leave_saved_state(resources):
    from sqlalchemy import event
    from sqlalchemy.exc import OperationalError

    from app.channels.service import ChannelLinkService, ChannelServiceError

    repo, prior, provider, proofs, quota = resources
    service = ChannelLinkService(provider, proofs, quota, repo)
    engine = repo._sessions.kw["bind"]

    def fail(_conn, _cursor, statement, _parameters, _context, _executemany):
        if statement.lstrip().upper().startswith(("SELECT", "DELETE", "INSERT")):
            raise OperationalError(statement, {}, Exception("fixture failure"))

    event.listen(engine, "before_cursor_execute", fail)
    try:
        with pytest.raises(ChannelServiceError, match="storage_read_failed"):
            asyncio.run(service.read("a"))
        with pytest.raises(ChannelServiceError, match="storage_write_failed"):
            asyncio.run(service.unlink("a", "old"))
        with pytest.raises(ChannelServiceError, match="storage_write_failed"):
            asyncio.run(service.confirm("a", "p", proofs.issue("a", "p").token))
    finally:
        event.remove(engine, "before_cursor_execute", fail)
    assert repo.get("a") == prior
