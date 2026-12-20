import base64

from fastapi.testclient import TestClient

from app.main import create_app


def test_channel_resources_lifespan_and_cors(tmp_path):
    from app.channels.settings import ChannelSettings

    settings = ChannelSettings(
        twitch_secret=base64.b64encode(b"x" * 32).decode(), preview_secret=b"y" * 32,
        faceit_key="fixture-key", allowed_origins=("https://extension.example.test",),
    )
    app = create_app("sqlite:///" + str(tmp_path / "test.db"), channel_settings=settings)
    with TestClient(app) as client:
        assert app.state.channel_service is not None
        assert app.state.channel_authorization is not None
        http = app.state.faceit_http
        assert not http.is_closed
        assert client.get("/health").status_code == 200
        allowed = client.options("/api/v1/channels/a/faceit-link", headers={
            "Origin": "https://extension.example.test", "Access-Control-Request-Method": "PUT",
            "Access-Control-Request-Headers": "authorization,content-type",
        })
        assert allowed.headers["access-control-allow-origin"] == "https://extension.example.test"
        denied = client.options("/api/v1/channels/a/faceit-link", headers={
            "Origin": "https://other.example.test", "Access-Control-Request-Method": "PUT",
        })
        assert "access-control-allow-origin" not in denied.headers
    assert http.is_closed
    assert app.state.channel_service is None


def test_missing_credentials_fail_closed(tmp_path):
    from app.channels.settings import ChannelSettings

    app = create_app("sqlite:///" + str(tmp_path / "test.db"), channel_settings=ChannelSettings())
    with TestClient(app) as client:
        assert app.state.channel_service is None
        assert app.state.channel_authorization is None
        assert client.get("/health").status_code == 200
