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
        return httpx.Response(200, json={
            "player_id": "p", "nickname": "Canonical",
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
