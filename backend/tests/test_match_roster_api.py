import httpx
from fastapi.testclient import TestClient
from test_channel_acceptance import SETTINGS, database, headers

from app.main import create_app
from app.matches.settings import MatchSettings

PATH = "/api/v1/channels/{channel_id}/match-roster"


def path(channel):
    return PATH.format(channel_id=channel)


def app_for(tmp_path, **settings):
    def provider(_):
        raise AssertionError("Viewer read must not call FACEIT")
    return create_app(database(tmp_path), channel_settings=SETTINGS,
                      match_settings=MatchSettings(**settings),
                      provider_transport=httpx.MockTransport(provider))


def test_roster_read_signed_roles_and_isolation(tmp_path):
    app = app_for(tmp_path)
    with TestClient(app) as client:
        for role in ("viewer", "moderator", "broadcaster"):
            response = client.get(path("a"), headers=headers("a", role))
            assert response.status_code == 200
            assert response.headers["cache-control"] == "no-store"
            assert response.json() == {"state": "unconfigured", "roster": None, "grace_remaining_ms": None}
        response = client.get(path("b"), headers=headers("a", "viewer"))
        assert response.status_code == 403
        assert response.json()["detail"]["code"] == "matches.access_denied"
        response = client.get(path("a"))
        assert response.status_code == 401
        assert response.headers["www-authenticate"] == "Bearer"
        assert response.json()["detail"]["code"] == "matches.invalid_token"
        assert client.get(path("a"), headers=headers("a", "external")).status_code == 403


def test_roster_quota_is_scoped_after_authorization(tmp_path):
    app = app_for(tmp_path, roster_reads_per_minute=1)
    with TestClient(app) as client:
        for _ in range(2):
            assert client.get(path("a"), headers=headers("b", "viewer")).status_code == 403
        assert client.get(path("a"), headers=headers("a", "viewer")).status_code == 200
        response = client.get(path("a"), headers=headers("a", "viewer"))
        assert response.status_code == 429
        assert response.json()["detail"]["code"] == "matches.roster_rate_limited"
        assert int(response.headers["retry-after"]) > 0
        assert client.get(path("b"), headers=headers("b", "viewer")).status_code == 200


def test_schema_matches_operations_and_response_families():
    schema = create_app().openapi()
    read = schema["paths"][PATH]["get"]
    assert read["operationId"] == "getChannelRoster"
    assert read["security"] == [{"BearerAuth": []}]
    assert set(read["responses"]) == {"200", "401", "403", "429", "500", "503"}
    webhook = schema["paths"]["/api/v1/matches/faceit/webhook"]["post"]
    assert webhook["operationId"] == "receiveFaceitNotification"
    assert webhook["security"] == [{"FaceitWebhookToken": []}]
    assert set(webhook["responses"]) == {"204", "400", "401", "413", "422", "429", "503"}
    assert "content" not in webhook["responses"]["204"]
    components = schema["components"]["schemas"]
    assert {"AvailableRosterState", "GraceRosterState", "HiddenRosterState",
            "MatchRoster", "FaceitNotification"} <= set(components)
    for operation in (read, webhook):
        assert all(response["headers"]["Cache-Control"]["schema"]["const"] == "no-store"
                   for response in operation["responses"].values())



def test_available_grace_and_malformed_snapshot_route(tmp_path, monkeypatch):
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from test_match_roster_read import link
    from test_match_verification_repository import eligible

    from app.db import enable_sqlite_foreign_keys
    from app.integrations.faceit.notifications import normalize_notification
    from app.matches.intake_repository import IntakeRepository
    from app.matches.models import Match
    from app.matches.roster_service import RosterService
    from app.matches.verification_repository import VerificationRepository
    from app.matches.work_repository import WorkRepository

    url = database(tmp_path)
    engine = create_engine(url)
    enable_sqlite_foreign_keys(engine)
    sessions = sessionmaker(engine)
    link(sessions, "a", "p1-0")
    IntakeRepository(sessions).accept(normalize_notification({
        "event": "match_object_created", "payload": {"id": "m"},
    }), 10)
    claim = WorkRepository(sessions).claim_due(10)
    VerificationRepository(sessions).complete(claim, eligible("m", 42), 11)
    engine.dispose()

    app = create_app(url, channel_settings=SETTINGS, match_clock=lambda: 12,
                     match_settings=MatchSettings())
    with TestClient(app) as client:
        auth = headers("a", "viewer")
        response = client.get(path("a"), headers=auth)
        assert response.json()["state"] == "available"
        assert len(response.json()["roster"]["teams"][0]["players"]) == 5
        with app.state.session_factory.begin() as session:
            session.get(Match, "m").first_failure_at_ms = 11
        grace = client.get(path("a"), headers=auth).json()
        assert grace["grace_remaining_ms"] == 59999
        assert grace["grace_started_at_ms"] == 11
        monkeypatch.setattr(RosterService, "read", lambda *_: {
            "state": "available", "roster": None, "grace_remaining_ms": None,
        })
        failed = client.get(path("a"), headers=auth)
        assert failed.status_code == 500
        assert failed.json()["detail"]["code"] == "matches.storage_read_failed"
        assert failed.headers["cache-control"] == "no-store"
