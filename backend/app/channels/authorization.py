import base64
import binascii
import math

import jwt


class AuthorizationError(Exception):
    """The request has no verified channel-owner authority."""


class TwitchAuthorization:
    def __init__(self, encoded_secret: str) -> None:
        try:
            self.key = base64.b64decode(encoded_secret, validate=True)
        except (ValueError, binascii.Error):
            raise ValueError("Invalid Twitch extension secret configuration") from None
        if not self.key:
            raise ValueError("Missing Twitch extension secret")

    def verify(self, token: str | None, requested_channel: str) -> str:
        if not token:
            raise AuthorizationError("invalid_token")
        try:
            claims = jwt.decode(token, self.key, algorithms=["HS256"], options={"require": ["exp"]})
            expiry = claims["exp"]
            channel = claims.get("channel_id")
            if (type(expiry) not in (int, float) or not math.isfinite(expiry)
                    or not isinstance(channel, str) or not channel.strip()):
                raise AuthorizationError("invalid_token")
        except (jwt.InvalidTokenError, ValueError, TypeError, OverflowError):
            raise AuthorizationError("invalid_token") from None

        if claims.get("role") != "broadcaster" or channel != requested_channel:
            raise AuthorizationError("access_denied")
        return channel
