import base64
import time

import jwt
import pytest

KEY = b"fixture-twitch-secret-32-bytes!!!"
SECRET = base64.b64encode(KEY).decode()


def token(**changes):
    claims = {"channel_id": "channel-a", "role": "broadcaster", "exp": int(time.time()) + 300}
    claims.update(changes)
    return jwt.encode(claims, KEY, algorithm="HS256")


def test_authorized_channel_uses_signed_scope():
    from app.channels.authorization import AuthorizationError, TwitchAuthorization

    verifier = TwitchAuthorization(SECRET)
    assert verifier.verify(token(), "channel-a") == "channel-a"
    with pytest.raises(AuthorizationError, match="access_denied"):
        verifier.verify(token(), "channel-b")


@pytest.mark.parametrize("value", [
    None, "", "invalid", token(exp=1), token(exp=None), token(channel_id=""),
    token(channel_id=123), token(exp="9999999999"),
    jwt.encode({"channel_id": "channel-a", "role": "broadcaster", "exp": 9999999999},
               b"unrelated-fixture-key-32-characters", algorithm="HS256"),
    jwt.encode({"channel_id": "channel-a", "role": "broadcaster", "exp": 9999999999},
               KEY + b"fixture-extra-secret", algorithm="HS384"),
])
def test_invalid_tokens_are_rejected(value):
    from app.channels.authorization import AuthorizationError, TwitchAuthorization

    with pytest.raises(AuthorizationError, match="invalid_token"):
        TwitchAuthorization(SECRET).verify(value, "channel-a")


@pytest.mark.parametrize("role", ["viewer", "moderator", "external", None])
def test_non_owner_is_denied(role):
    from app.channels.authorization import AuthorizationError, TwitchAuthorization

    with pytest.raises(AuthorizationError, match="access_denied"):
        TwitchAuthorization(SECRET).verify(token(role=role), "channel-a")
