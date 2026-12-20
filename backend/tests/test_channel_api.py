import base64
import time
from pathlib import Path

import httpx
import jwt
import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import URL

from app.channels.settings import ChannelSettings
from app.main import create_app

KEY = b"fixture-twitch-api-key-32-bytes!!"
BASE = "/api/v1/channels/a/faceit-link"


def auth(channel="a", role="broadcaster"):
    token = jwt.encode({"channel_id": channel, "role": role, "exp": int(time.time()) + 60},
                       KEY, algorithm="HS256")
    return {"Authorization": "Bearer " + token}


@pytest.fixture
def api(tmp_path):
    url = URL.create("sqlite", database=str(tmp_path / "api.db"))
    config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    config.attributes["database_url"] = url
    command.upgrade(config, "head")
    requests = []

    def provider(request):
        requests.append(request)
        nickname = request.url.params.get("nickname", "Canonical")
        if nickname == "missing":
            return httpx.Response(404)
        if nickname == "limit":
            return httpx.Response(429, headers={"Retry-After": "8"})
        player = "q" if nickname == "Second" or request.url.path.endswith("/q") else "p"
        return httpx.Response(200, json={
            "player_id": player, "nickname": "Canonical" if player == "p" else "Second",
            "faceit_url": "https://www.faceit.com/en/players/Canonical",
            "games": {} if nickname == "ineligible" else {"cs2": {"game_player_id": "steam"}},
        })

    settings = ChannelSettings(base64.b64encode(KEY).decode(), b"preview-fixture-secret-32-bytes!!",
                               "fixture-key")
    app = create_app(url, channel_settings=settings, provider_transport=httpx.MockTransport(provider))
    with TestClient(app) as client:
        yield client, requests


def test_read_preview_contract(api):
    client, requests = api
    read = client.get(BASE, headers=auth())
    assert read.status_code == 200
    assert read.json() == {"link": None}
    assert read.headers["cache-control"] == "no-store"
    success = client.post(BASE + "/preview", json={"nickname": " Canonical "}, headers=auth())
    assert success.status_code == 200
    preview = success.json()
    assert preview["profile"]["faceit_player_id"] == "p"
    assert preview["cs2_eligible"] is True
    assert preview["preview_proof"]
    assert preview["preview_expires_at"].endswith("Z")
    assert requests[0].url.params["nickname"] == "Canonical"
    ineligible = client.post(BASE + "/preview", json={"nickname": "ineligible"}, headers=auth())
    assert ineligible.json()["cs2_eligible"] is False
    assert "preview_proof" not in ineligible.json()
    assert client.get(BASE, headers=auth()).json() == {"link": None}


@pytest.mark.parametrize(("nickname", "status", "code"), [
    ("  ", 400, "invalid_nickname"), ("missing", 404, "profile_not_found"),
    ("limit", 429, "provider_rate_limited"), (3, 422, "invalid_request"),
])
def test_preview_errors_are_structured(api, nickname, status, code):
    client, _ = api
    response = client.post(BASE + "/preview", json={"nickname": nickname}, headers=auth())
    assert response.status_code == status
    assert response.json()["detail"]["code"] == "channel_links." + code
    assert response.headers["cache-control"] == "no-store"
    if status == 429:
        assert response.headers["retry-after"] == "8"


@pytest.mark.parametrize("headers", [{}, auth("b"), auth(role="viewer")])
def test_private_read_and_lookup_denied_before_provider(api, headers):
    client, requests = api
    for response in (client.get(BASE, headers=headers),
                     client.post(BASE + "/preview", json={"nickname": "Name"}, headers=headers)):
        assert response.status_code == (403 if headers else 401)
        assert response.headers["cache-control"] == "no-store"
        assert response.json()["detail"]["code"] in {
            "channel_links.invalid_token", "channel_links.access_denied"}
        if not headers:
            assert response.headers["www-authenticate"] == "Bearer"
    assert requests == []


def test_confirm_replace_and_identity_bound_unlink(api):
    client, requests = api
    headers = auth()

    def confirm(nickname):
        preview = client.post(BASE + "/preview", json={"nickname": nickname}, headers=headers).json()
        response = client.put(BASE, headers=headers, json={
            "faceit_player_id": preview["profile"]["faceit_player_id"],
            "preview_proof": preview["preview_proof"],
        })
        assert response.status_code == 200
        assert response.headers["cache-control"] == "no-store"
        return response.json()["link"]

    first = confirm("Canonical")
    assert first["twitch_channel_id"] == "a"
    assert client.get(BASE, headers=headers).json()["link"] == first
    assert confirm("Canonical") == first
    second = confirm("Second")
    assert second["faceit_player_id"] == "q"
    stale = client.delete(BASE, headers=headers, params={"expected_player_id": "p"})
    assert stale.status_code == 409
    assert stale.json()["detail"]["code"] == "channel_links.stale_unlink"
    assert stale.json()["detail"]["details"]["current_link"] == second
    assert client.get(BASE, headers=headers).json()["link"] == second
    for _ in range(2):
        response = client.delete(BASE, headers=headers, params={"expected_player_id": "q"})
        assert response.status_code == 200
        assert response.json() == {"link": None}
    assert requests[-1].url.path.endswith("/q")


def test_mutation_errors_and_authorization(api):
    client, requests = api
    for headers in ({}, auth("b"), auth(role="viewer")):
        response = client.put(BASE, headers=headers, json={"faceit_player_id": "p", "preview_proof": "bad"})
        assert response.status_code == (403 if headers else 401)
        assert client.delete(BASE, headers=headers, params={"expected_player_id": "p"}).status_code == response.status_code
    assert requests == []
    bad = client.put(BASE, headers=auth(), json={"faceit_player_id": "p", "preview_proof": "bad"})
    assert bad.status_code == 400
    assert bad.json()["detail"]["code"] == "channel_links.invalid_preview"
    assert requests == []
    assert client.delete(BASE, headers=auth()).status_code == 422
    assert client.put(BASE, headers=auth(), json={"faceit_player_id": "p", "preview_proof": ""}).status_code == 422
