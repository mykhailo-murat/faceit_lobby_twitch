import asyncio

import httpx
import pytest


def profile(player="p", games=None):
    return {"player_id": player, "nickname": "Canonical",
            "faceit_url": "https://www.faceit.com/{lang}/players/Canonical",
            "games": {"cs2": {"game_player_id": "steam"}} if games is None else games}


def test_exact_lookup_and_identity_revalidation():
    from app.integrations.faceit.client import FaceitClient

    requests = []

    def handler(request):
        requests.append(request)
        return httpx.Response(200, json=profile())

    async def exercise():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
            client = FaceitClient(http, "fixture-key")
            found = await client.lookup("Canonical")
            assert found.player_id == "p"
            assert found.nickname == "Canonical"
            assert found.profile_url == "https://www.faceit.com/en/players/Canonical"
            assert found.cs2_eligible
            assert await client.revalidate("p") == found

    asyncio.run(exercise())
    assert requests[0].url.path == "/data/v4/players"
    assert dict(requests[0].url.params) == {"nickname": "Canonical"}
    assert requests[1].url.path == "/data/v4/players/p"
    assert all(r.headers["authorization"] == "Bearer fixture-key" for r in requests)


@pytest.mark.parametrize(("status", "payload", "reason"), [
    (400, {}, "invalid_nickname"), (404, {}, "profile_not_found"),
    (429, {}, "provider_rate_limited"), (503, {}, "provider_unavailable"),
    (200, {}, "provider_invalid_response"),
    (200, dict(profile(), faceit_url="https://evil.test/players/Canonical"), "provider_invalid_response"),
])
def test_provider_failure_classification(status, payload, reason):
    from app.integrations.faceit.client import FaceitClient, ProviderError

    async def exercise():
        transport = httpx.MockTransport(lambda _: httpx.Response(
            status, json=payload, headers={"Retry-After": "15"}))
        async with httpx.AsyncClient(transport=transport) as http:
            with pytest.raises(ProviderError, match=reason) as failure:
                await FaceitClient(http, "fixture-key").lookup("Name")
            if status == 429:
                assert failure.value.retry_after == 15

    asyncio.run(exercise())


def test_cs2_absence_identity_mismatch_and_deadline():
    from app.integrations.faceit.client import FaceitClient, ProviderError

    async def exercise():
        async with httpx.AsyncClient(transport=httpx.MockTransport(
                lambda _: httpx.Response(200, json=profile("other", {})))) as http:
            client = FaceitClient(http, "fixture-key")
            assert not (await client.lookup("Name")).cs2_eligible
            with pytest.raises(ProviderError, match="player_id_mismatch"):
                await client.revalidate("p")

        async def delayed(_):
            await asyncio.sleep(1)
            return httpx.Response(200, json=profile())

        async with httpx.AsyncClient(transport=httpx.MockTransport(delayed)) as http:
            with pytest.raises(ProviderError, match="provider_timeout"):
                await FaceitClient(http, "fixture-key", deadline=0.01).lookup("Name")

    asyncio.run(exercise())


@pytest.mark.parametrize("url", [
    "https://www.faceit.com/en/players/Nick%ZZ",
    "https://www.faceit.com/en/players/{}",
    "https://www.faceit.com/en/players/Nick/../../",
    "https://www.faceit.com/en/players/%2e%2e",
    "https://www.faceit.com/en/players/%2fother",
    "https://www.faceit.com/en/players/%C2%85",
    "https://www.faceit.com/en/players/Nick\\other",
])
def test_malformed_or_non_profile_urls_are_rejected(url):
    from app.integrations.faceit.client import FaceitClient, ProviderError

    async def exercise():
        async with httpx.AsyncClient(transport=httpx.MockTransport(
                lambda _: httpx.Response(200, json=dict(profile(), faceit_url=url)))) as http:
            with pytest.raises(ProviderError, match="provider_invalid_response"):
                await FaceitClient(http, "fixture-key").lookup("Name")

    asyncio.run(exercise())


def test_encoded_non_whitespace_unicode_segment_is_accepted():
    from app.integrations.faceit.client import normalize_profile_url

    url = "https://www.faceit.com/en/players/%EF%BB%BF"
    assert normalize_profile_url(url) == url
