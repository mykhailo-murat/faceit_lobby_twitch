import base64
import json
import time
from pathlib import Path

import httpx
import jwt
import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import URL, event, text
from sqlalchemy.exc import SQLAlchemyError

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
        if nickname in {"malformed-unicode", "malformed-cs2", "uppercase-host"}:
            profile = {
                "player_id": "p", "nickname": "Canonical",
                "faceit_url": "https://www.faceit.com/en/players/Canonical",
                "games": {"cs2": {"game_player_id": "steam"}},
            }
            if nickname == "malformed-unicode":
                profile["nickname"] = "\ud800"
            elif nickname == "malformed-cs2":
                profile["games"]["cs2"]["game_player_id"] = 123
            else:
                profile["faceit_url"] = "https://WWW.FACEIT.COM/en/players/Canonical"
            return httpx.Response(200, content=json.dumps(profile).encode())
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


def test_unencodable_nickname_rejected_before_quota(api):
    client, requests = api
    response = client.post(BASE + "/preview", headers={**auth(), "Content-Type": "application/json"},
                           content=br'{"nickname":"\ud800"}')
    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "channel_links.invalid_nickname"
    assert response.headers["cache-control"] == "no-store"
    assert requests == []
    for _ in range(10):
        assert client.post(BASE + "/preview", headers=auth(), json={"nickname": "Canonical"}).status_code == 200
    assert client.post(BASE + "/preview", headers=auth(), json={"nickname": "Canonical"}).status_code == 429


@pytest.mark.parametrize("nickname", ["malformed-unicode", "malformed-cs2"])
def test_malformed_provider_data_is_structured(api, nickname):
    client, _ = api
    response = client.post(BASE + "/preview", headers=auth(), json={"nickname": nickname})
    assert response.status_code == 502
    assert response.json()["detail"]["code"] == "channel_links.provider_invalid_response"
    assert response.headers["cache-control"] == "no-store"


def test_public_faceit_url_is_normalized_to_contract(api):
    client, _ = api
    response = client.post(BASE + "/preview", headers=auth(), json={"nickname": "uppercase-host"})
    assert response.status_code == 200
    assert response.json()["profile"]["faceit_profile_url"] == "https://www.faceit.com/en/players/Canonical"


def test_post_commit_failures_remain_ambiguous_for_save_and_unlink(api):
    client, _ = api
    preview = client.post(BASE + "/preview", headers=auth(), json={"nickname": "Canonical"}).json()
    session_type = client.app.state.session_factory.class_

    def fail_after_commit(_session):
        raise SQLAlchemyError("fixture after commit")

    event.listen(session_type, "after_commit", fail_after_commit)
    try:
        saved = client.put(BASE, headers=auth(), json={
            "faceit_player_id": "p", "preview_proof": preview["preview_proof"]})
        assert saved.status_code == 500
        assert "storage_write_failed" not in saved.text
        assert saved.headers["cache-control"] == "no-store"
        assert client.get(BASE, headers=auth()).json()["link"]["faceit_player_id"] == "p"
        removed = client.delete(BASE, headers=auth(), params={"expected_player_id": "p"})
        assert removed.status_code == 500
        assert "storage_write_failed" not in removed.text
        assert removed.headers["cache-control"] == "no-store"
        assert client.get(BASE, headers=auth()).json() == {"link": None}
    finally:
        event.remove(session_type, "after_commit", fail_after_commit)


def test_published_channel_schema_matches_contract():
    schema = create_app().openapi()
    assert schema["components"]["securitySchemes"]["BearerAuth"]["scheme"] == "bearer"
    path = "/api/v1/channels/{channel_id}/faceit-link"
    contracted = {
        ("get", ""): ({"200", "401", "403", "500"}, "getChannelLink"),
        ("post", "/preview"): ({"200", "400", "401", "403", "404", "422", "429", "502", "503", "504"},
                               "previewFaceitProfile"),
        ("put", ""): ({"200", "400", "401", "403", "404", "409", "422", "429", "500", "502", "503", "504"},
                      "confirmChannelLink"),
        ("delete", ""): ({"200", "401", "403", "409", "422", "500"}, "unlinkChannelLink"),
    }
    for (method, suffix), (statuses, operation_id) in contracted.items():
        operation = schema["paths"][path + suffix][method]
        assert operation["operationId"] == operation_id
        assert operation["security"] == [{"BearerAuth": []}]
        assert not any(parameter["name"].lower() == "authorization"
                       for parameter in operation.get("parameters", []))
        responses = operation["responses"]
        assert set(responses) == statuses
        for status, response in responses.items():
            assert response["headers"]["Cache-Control"]["schema"]["const"] == "no-store"
            assert response["content"]["application/json"]["schema"]
            if status == "401":
                assert "WWW-Authenticate" in response["headers"]
            if status == "429":
                assert "Retry-After" in response["headers"]
        if "422" in responses:
            error = responses["422"]["content"]["application/json"]["schema"]
            assert "HTTPValidationError" not in str(error)
    models = schema["components"]["schemas"]
    for model in ("FaceitProfile", "ChannelLink", "LinkedState", "UnconfiguredState",
                  "EligibleProfilePreview", "IneligibleProfilePreview", "ErrorEnvelope"):
        assert models[model]["additionalProperties"] is False


def test_existing_uppercase_host_link_remains_readable(api):
    client, _ = api
    with client.app.state.session_factory.begin() as session:
        session.execute(text("INSERT INTO channel_links VALUES ('a','p','Canonical',"
                             "'https://WWW.FACEIT.COM/en/players/Canonical')"))
    response = client.get(BASE, headers=auth())
    assert response.status_code == 200
    assert response.json()["link"] == {
        "twitch_channel_id": "a", "faceit_player_id": "p", "faceit_nickname": "Canonical",
        "faceit_profile_url": "https://www.faceit.com/en/players/Canonical",
    }
    with client.app.state.session_factory() as session:
        assert session.execute(text("SELECT faceit_profile_url FROM channel_links")).scalar_one() == (
            "https://WWW.FACEIT.COM/en/players/Canonical")
