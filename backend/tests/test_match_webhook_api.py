import logging

import httpx
from fastapi.testclient import TestClient
from sqlalchemy import select
from test_channel_acceptance import SETTINGS, database

from app.main import create_app
from app.matches.models import Match, MatchEventReceipt

PATH = "/api/v1/matches/faceit/webhook"
TOKEN = "fixture-webhook-token-not-real-12345"
HEADERS = {"X-Faceit-Webhook-Token": TOKEN}


def make_app(tmp_path, *, token=TOKEN, limit=120):
    from app.matches.settings import MatchSettings
    return create_app(database(tmp_path), channel_settings=SETTINGS,
                      match_settings=MatchSettings(webhook_token=token, webhook_events_per_minute=limit),
                      provider_transport=httpx.MockTransport(lambda _: httpx.Response(503)))


def event(name="match_object_created", match_id="m"):
    return {"event": name, "payload": {"id": match_id}}


def assert_error(response, status, code):
    assert response.status_code == status
    assert response.headers["cache-control"] == "no-store"
    assert response.json()["detail"]["code"] == "matches." + code
    assert TOKEN not in response.text


def test_webhook_auth_precedes_streaming_and_json_validation(tmp_path):
    app = make_app(tmp_path)
    with TestClient(app) as client:
        assert_error(client.post(PATH, content=b"x" * 1048577), 401, "invalid_webhook_token")
        assert_error(client.post(PATH, headers=HEADERS, content=b"x" * 1048577), 413, "notification_too_large")
        assert_error(client.post(PATH, headers=HEADERS, content=b"{"), 400, "invalid_notification_json")
        assert_error(client.post(PATH, headers=HEADERS, json={"event": "match_status_ready"}), 422,
                     "invalid_notification")
        with app.state.session_factory() as session:
            assert session.scalars(select(MatchEventReceipt)).all() == []


def test_webhook_commit_duplicate_terminal_and_ignored(tmp_path):
    app = make_app(tmp_path)
    with TestClient(app) as client:
        for data in (event(), event(), {"event": "demo_ready"}, event("match_status_finished")):
            response = client.post(PATH, headers=HEADERS, json=data)
            assert response.status_code == 204
            assert response.content == b""
            assert response.headers["cache-control"] == "no-store"
        with app.state.session_factory() as session:
            assert len(session.scalars(select(MatchEventReceipt)).all()) == 2
            assert session.get(Match, "m").lifecycle_state == "finished"


def test_webhook_admission_counts_ignored_and_duplicate(tmp_path):
    app = make_app(tmp_path, limit=2)
    with TestClient(app) as client:
        assert client.post(PATH, headers=HEADERS, json={"event": "other"}).status_code == 204
        assert client.post(PATH, headers=HEADERS, json=event()).status_code == 204
        response = client.post(PATH, headers=HEADERS, json=event())
        assert_error(response, 429, "webhook_rate_limited")
        assert int(response.headers["retry-after"]) > 0


def test_missing_webhook_configuration_and_ambiguous_commit(tmp_path):
    app = make_app(tmp_path, token="")
    with TestClient(app) as client:
        assert_error(client.post(PATH, headers=HEADERS, json=event()), 503, "webhook_unavailable")
    app = make_app(tmp_path)
    from app.matches.intake_repository import MatchCommitUnknown

    class Uncertain:
        def accept(self, *_):
            raise MatchCommitUnknown()

    with TestClient(app) as client:
        app.state.match_intake = Uncertain()
        assert_error(client.post(PATH, headers=HEADERS, json=event()), 503, "webhook_storage_unavailable")


def test_webhook_records_safe_operational_dispositions(tmp_path, caplog):
    app = make_app(tmp_path, limit=3)
    caplog.set_level(logging.INFO, logger="app.matches.routes")
    with TestClient(app) as client:
        assert client.post(PATH, headers={"X-Faceit-Webhook-Token": "forged-secret"}, json=event()).status_code == 401
        assert client.post(PATH, headers=HEADERS, content=b"private-payload" * 100000).status_code == 413
        assert client.post(PATH, headers=HEADERS, content=b"private-payload").status_code == 400
        assert client.post(PATH, headers=HEADERS, json={"event": "match_status_ready"}).status_code == 422
        assert client.post(PATH, headers=HEADERS, json=event()).status_code == 204
        assert client.post(PATH, headers=HEADERS, json=event()).status_code == 204
        assert client.post(PATH, headers=HEADERS, json={"event": "private-payload"}).status_code == 204
        assert client.post(PATH, headers=HEADERS, json=event("match_status_finished")).status_code == 429
        assert client.post(PATH, headers=HEADERS, json=event("match_status_finished")).status_code == 429
        messages = [record.getMessage() for record in caplog.records if record.name == "app.matches.routes"]
        for reason in ("invalid_webhook_token", "notification_too_large", "invalid_notification_json",
                       "invalid_notification", "accepted", "duplicate", "ignored", "webhook_rate_limited"):
            assert any(reason in message for message in messages), reason
        assert app.state.match_webhook_rejections["webhook_rate_limited"] == 2
        assert not any(secret in " ".join(messages) for secret in (TOKEN, "forged-secret", "private-payload"))
        with app.state.session_factory() as session:
            assert len(session.scalars(select(MatchEventReceipt)).all()) == 1
            assert session.get(Match, "m").lifecycle_state != "finished"
