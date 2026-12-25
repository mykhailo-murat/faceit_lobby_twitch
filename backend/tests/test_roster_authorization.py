from importlib.util import find_spec

import pytest
from test_channel_authorization import SECRET, token

from app.channels.authorization import AuthorizationError, TwitchAuthorization


@pytest.mark.parametrize("role", ["viewer", "moderator", "broadcaster"])
def test_roster_read_is_scoped_to_signed_channel(role):
    verifier = TwitchAuthorization(SECRET)
    assert hasattr(verifier, "verify_roster"), "Roster read authorization policy missing"
    assert verifier.verify_roster(token(role=role, user_id=None), "channel-a") == "channel-a"
    with pytest.raises(AuthorizationError, match="access_denied"):
        verifier.verify_roster(token(role=role), "channel-b")
    if role != "broadcaster":
        with pytest.raises(AuthorizationError, match="access_denied"):
            verifier.verify(token(role=role), "channel-a")


@pytest.mark.parametrize("credentials", [None, "malformed", token(exp=1), token(channel_id="")])
def test_roster_rejects_unverified_claims(credentials):
    verifier = TwitchAuthorization(SECRET)
    assert hasattr(verifier, "verify_roster")
    with pytest.raises(AuthorizationError, match="invalid_token"):
        verifier.verify_roster(credentials, "channel-a")


@pytest.mark.parametrize("role", ["external", "unknown", None])
def test_roster_rejects_unknown_roles(role):
    verifier = TwitchAuthorization(SECRET)
    assert hasattr(verifier, "verify_roster")
    with pytest.raises(AuthorizationError, match="access_denied"):
        verifier.verify_roster(token(role=role), "channel-a")


def test_authorization_implementation_is_shared():
    assert find_spec("app.shared") is not None
    assert find_spec("app.shared.authorization") is not None
    with pytest.raises(ValueError):
        TwitchAuthorization("invalid")
