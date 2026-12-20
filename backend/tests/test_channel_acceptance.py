import asyncio
import base64
import os
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Event

import httpx
import jwt
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import URL, text

from app.channels.settings import ChannelSettings
from app.main import create_app

KEY = b"test-channel-acceptance-secret!!"
SETTINGS = ChannelSettings(base64.b64encode(KEY).decode(), b"acceptance-preview-secret-32bytes",
                           "fixture-provider-key")


def headers(channel, role="broadcaster", signing_key=KEY):
    token = jwt.encode({"channel_id": channel, "role": role, "exp": int(time.time()) + 900},
                       signing_key, algorithm="HS256")
    return {"Authorization": "Bearer " + token}


def endpoint(channel):
    return f"/api/v1/channels/{channel}/faceit-link"


def database(tmp_path):
    url = URL.create("sqlite", database=str(tmp_path / "acceptance.sqlite3"))
    config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    config.attributes["database_url"] = url
    command.upgrade(config, "head")
    return url


def provider_profile(player):
    return {"player_id": player, "nickname": player,
            "faceit_url": f"https://www.faceit.com/en/players/{player}",
            "games": {"cs2": {"game_player_id": "fixture-steam"}}}


def preview(client, channel, player):
    response = client.post(endpoint(channel) + "/preview", headers=headers(channel),
                           json={"nickname": player})
    assert response.status_code == 200
    return response.json()


def confirm(client, channel, selection):
    response = client.put(endpoint(channel), headers=headers(channel), json={
        "faceit_player_id": selection["profile"]["faceit_player_id"],
        "preview_proof": selection["preview_proof"],
    })
    assert response.status_code == 200, response.json()
    return response.json()["link"]


def test_concurrent_commits_restart_stale_unlink_and_authorization(tmp_path):
    url = database(tmp_path)
    calls = []
    entered: dict[str, Event] = {}
    release: dict[str, Event] = {}

    async def provider(request):
        player = request.url.params.get("nickname") or request.url.path.rsplit("/", 1)[-1]
        calls.append(player)
        if not request.url.params and player in release:
            entered[player].set()
            assert await asyncio.to_thread(release[player].wait, 5), "Confirmation gate was not released"
        return httpx.Response(200, json=provider_profile(player))

    def app():
        return create_app(url, channel_settings=SETTINGS,
                          provider_transport=httpx.MockTransport(provider))

    with TestClient(app()) as client:
        a = confirm(client, "a", preview(client, "a", "shared"))
        b = confirm(client, "b", preview(client, "b", "shared"))
        before = len(calls)
        for denied in ({}, headers("b"), headers("a", "viewer"), headers("a", signing_key=b"wrong" * 8)):
            for method, suffix, kwargs in [
                ("GET", "", {}), ("POST", "/preview", {"json": {"nickname": "bad"}}),
                ("PUT", "", {"json": {"faceit_player_id": "shared", "preview_proof": "x"}}),
                ("DELETE", "", {"params": {"expected_player_id": "shared"}}),
            ]:
                response = client.request(method, endpoint("a") + suffix, headers=denied, **kwargs)
                assert response.status_code in (401, 403)
                assert "shared" not in response.text
        assert len(calls) == before
        assert client.get(endpoint("a"), headers=headers("a")).json()["link"] == a
        first = preview(client, "a", "first")
        second = preview(client, "a", "second")
        selections = {"first": first, "second": second}
        for early, late in (("first", "second"), ("second", "first")):
            entered.update((player, Event()) for player in selections)
            release.update((player, Event()) for player in selections)
            with ThreadPoolExecutor(max_workers=2) as executor:
                futures = {player: executor.submit(confirm, client, "a", selection)
                           for player, selection in selections.items()}
                try:
                    assert all(gate.wait(5) for gate in entered.values())
                    release[early].set()
                    early_link = futures[early].result(timeout=5)
                    assert early_link["faceit_player_id"] == early
                    assert client.get(endpoint("a"), headers=headers("a")).json()["link"] == early_link
                    release[late].set()
                    final_link = futures[late].result(timeout=5)
                    assert final_link["faceit_player_id"] == late
                    assert client.get(endpoint("a"), headers=headers("a")).json()["link"] == final_link
                finally:
                    for gate in release.values():
                        gate.set()
            entered.clear()
            release.clear()
        stale = client.delete(endpoint("a"), headers=headers("a"), params={"expected_player_id": "shared"})
        assert stale.status_code == 409
        assert stale.json()["detail"]["details"]["current_link"]["faceit_player_id"] == "first"
        assert client.get(endpoint("b"), headers=headers("b")).json()["link"] == b
        with client.app.state.session_factory() as session:
            assert session.execute(text("SELECT count(*) FROM channel_links")).scalar_one() == 2

    with TestClient(app()) as client:
        assert client.get(endpoint("a"), headers=headers("a")).json()["link"]["faceit_player_id"] == "first"
        assert client.get(endpoint("b"), headers=headers("b")).json()["link"] == b
        assert client.delete(endpoint("a"), headers=headers("a"), params={"expected_player_id": "first"}).status_code == 200
    with TestClient(app()) as client:
        assert client.get(endpoint("a"), headers=headers("a")).json() == {"link": None}
        assert client.get(endpoint("b"), headers=headers("b")).json()["link"] == b


def test_failures_and_quota_preserve_association(tmp_path):
    url = database(tmp_path)

    def provider(request):
        name = request.url.params.get("nickname") or request.url.path.rsplit("/", 1)[-1]
        if name == "missing":
            return httpx.Response(404)
        if name == "limited":
            return httpx.Response(429, headers={"Retry-After": "4"})
        return httpx.Response(200, json=provider_profile(name))

    app = create_app(url, channel_settings=SETTINGS, provider_transport=httpx.MockTransport(provider))
    with TestClient(app) as client:
        original = confirm(client, "a", preview(client, "a", "shared"))
        assert client.post(endpoint("a") + "/preview", headers=headers("a"),
                           json={"nickname": "missing"}).status_code == 404
        assert client.post(endpoint("a") + "/preview", headers=headers("a"),
                           json={"nickname": "limited"}).status_code == 429
        candidate = preview(client, "a", "replacement")
        with app.state.session_factory.begin() as session:
            session.execute(text("CREATE TRIGGER fail_updates BEFORE UPDATE ON channel_links "
                                 "BEGIN SELECT RAISE(ABORT, 'fixture'); END"))
            session.execute(text("CREATE TRIGGER fail_deletes BEFORE DELETE ON channel_links "
                                 "BEGIN SELECT RAISE(ABORT, 'fixture'); END"))
        response = client.put(endpoint("a"), headers=headers("a"), json={
            "faceit_player_id": "replacement", "preview_proof": candidate["preview_proof"]})
        assert response.status_code == 500
        assert response.json()["detail"]["code"] == "channel_links.storage_write_failed"
        assert client.delete(endpoint("a"), headers=headers("a"), params={"expected_player_id": "shared"}).status_code == 500
        for _ in range(4):
            preview(client, "a", "shared")
        limited = client.post(endpoint("a") + "/preview", headers=headers("a"), json={"nickname": "shared"})
        assert limited.status_code == 429
        assert limited.json()["detail"]["code"] == "channel_links.rate_limit_exceeded"
        assert client.get(endpoint("a"), headers=headers("a")).json()["link"] == original
        assert preview(client, "b", "shared")["cs2_eligible"]


def test_ten_channel_integrity_across_three_restarts(tmp_path):
    url = database(tmp_path)
    cycle_seconds = float(os.getenv("CHANNEL_INTEGRITY_CYCLE_SECONDS", "0"))

    def provider(request):
        name = request.url.params.get("nickname") or request.url.path.rsplit("/", 1)[-1]
        return httpx.Response(200, json=provider_profile(name))

    def app():
        return create_app(url, channel_settings=SETTINGS, provider_transport=httpx.MockTransport(provider))

    channels = [f"channel-{i}" for i in range(10)]
    start = time.monotonic()
    for round_number in range(3):
        if cycle_seconds:
            time.sleep(max(0, start + round_number * cycle_seconds - time.monotonic()))
        with TestClient(app()) as client, ThreadPoolExecutor(max_workers=10) as workers:
            expected = dict(zip(channels, workers.map(
                lambda channel: confirm(client, channel, preview(client, channel, f"player-{round_number}-{channel}")),
                channels), strict=True))
            assert all(client.get(endpoint(channel), headers=headers(channel)).json()["link"] == expected[channel]
                       for channel in channels)
        with TestClient(app()) as client:
            for channel in channels:
                assert client.get(endpoint(channel), headers=headers(channel)).json()["link"] == expected[channel]
            with client.app.state.session_factory() as session:
                assert session.execute(text("SELECT count(*) FROM channel_links")).scalar_one() == 10
    if cycle_seconds:
        time.sleep(max(0, start + 3 * cycle_seconds - time.monotonic()))
    print("restart integrity: 30/30 current associations across three restarts")


def test_ten_channels_preserve_state_across_failure_waves(tmp_path):
    url = database(tmp_path)
    cycle_seconds = float(os.getenv("CHANNEL_FAILURE_CYCLE_SECONDS", "0"))
    channels = [f"channel-{i}" for i in range(10)]

    def provider(request):
        name = request.url.params.get("nickname") or request.url.path.rsplit("/", 1)[-1]
        if name == "missing":
            return httpx.Response(404)
        return httpx.Response(200, json=provider_profile(name))

    def app():
        return create_app(url, channel_settings=SETTINGS, provider_transport=httpx.MockTransport(provider))

    start = time.monotonic()
    checked = 0
    with TestClient(app()) as client, ThreadPoolExecutor(max_workers=10) as workers:
        current = dict(zip(channels, workers.map(
            lambda channel: confirm(client, channel, preview(client, channel, "shared")), channels), strict=True))
        # Independent successful write changes the association before a failed older removal.
        current[channels[0]] = confirm(client, channels[0], preview(client, channels[0], "newer"))
        stale = client.delete(endpoint(channels[0]), headers=headers(channels[0]),
                              params={"expected_player_id": "shared"})
        assert stale.status_code == 409

    for wave in range(5):
        if cycle_seconds:
            time.sleep(max(0, start + wave * cycle_seconds - time.monotonic()))
        with TestClient(app()) as client, ThreadPoolExecutor(max_workers=10) as workers:
            if wave in (1, 2):
                with client.app.state.session_factory.begin() as session:
                    statement = "UPDATE" if wave == 1 else "DELETE"
                    session.execute(text(f"CREATE TRIGGER fail_operation BEFORE {statement} ON channel_links "
                                         "BEGIN SELECT RAISE(ABORT, 'fixture'); END"))

            def attempt(channel):
                if wave == 0:
                    assert client.post(endpoint(channel) + "/preview", headers=headers(channel),
                                       json={"nickname": "missing"}).status_code == 404
                elif wave == 1:
                    selection = preview(client, channel, "other")
                    response = client.put(endpoint(channel), headers=headers(channel), json={
                        "faceit_player_id": "other", "preview_proof": selection["preview_proof"]})
                    assert response.status_code == 500
                elif wave == 2:
                    response = client.delete(endpoint(channel), headers=headers(channel),
                                             params={"expected_player_id": current[channel]["faceit_player_id"]})
                    assert response.status_code == 500
                elif wave == 3:
                    # A canceled selection has no mutation. The UI cancellation is exercised separately.
                    preview(client, channel, "other")
                else:
                    assert client.delete(endpoint(channel), headers=headers(channel, "viewer"),
                                         params={"expected_player_id": "shared"}).status_code == 403
                assert client.get(endpoint(channel), headers=headers(channel)).json()["link"] == current[channel]
                return 1

            checked += sum(workers.map(attempt, channels))
            if wave in (1, 2):
                with client.app.state.session_factory.begin() as session:
                    session.execute(text("DROP TRIGGER fail_operation"))
    if cycle_seconds:
        time.sleep(max(0, start + 5 * cycle_seconds - time.monotonic()))
    assert checked == 50
    print("failure/cancellation state preservation: 50/50 channel cases")
