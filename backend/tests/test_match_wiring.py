import base64
from importlib.util import find_spec

from fastapi.testclient import TestClient

from app.channels.settings import ChannelSettings
from app.main import create_app


def test_preview_and_webhook_capabilities_are_independent(tmp_path):
    assert find_spec("app.matches.settings") is not None, "Match settings missing"
    from app.matches.settings import MatchSettings

    channel = ChannelSettings(twitch_secret=base64.b64encode(b"x" * 32).decode(), faceit_key="test-provider")
    app = create_app("sqlite:///" + str(tmp_path / "wiring.db"), channel_settings=channel,
                     match_settings=MatchSettings(webhook_token="z" * 32))
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        assert app.state.channel_service is None
        assert app.state.roster_authorization is not None
        assert app.state.match_webhook_token == "z" * 32
        assert app.state.match_provider is not None

    app = create_app("sqlite:///" + str(tmp_path / "wiring.db"), channel_settings=channel,
                     match_settings=MatchSettings(webhook_token="test-provider"))
    with TestClient(app):
        assert app.state.match_webhook_token is None
        assert app.state.roster_authorization is not None
