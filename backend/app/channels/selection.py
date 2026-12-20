import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime

import jwt


class SelectionError(Exception):
    """Invalid or expired preview selection."""


@dataclass(frozen=True)
class PreviewProof:
    token: str
    expires_at: datetime


class PreviewProofs:
    def __init__(self, secret: bytes, clock: Callable[[], float] = time.time) -> None:
        if len(secret) < 32:
            raise ValueError("Preview signing key must be at least 32 bytes")
        self._secret = secret
        self._clock = clock

    def issue(self, channel_id: str, player_id: str) -> PreviewProof:
        expiry = int(self._clock()) + 600
        token = jwt.encode({
            "purpose": "channel-faceit-preview",
            "channel_id": channel_id,
            "player_id": player_id,
            "exp": expiry,
        }, self._secret, algorithm="HS256")
        return PreviewProof(token, datetime.fromtimestamp(expiry, UTC))

    def verify(self, token: str, channel_id: str, player_id: str) -> None:
        try:
            claims = jwt.decode(token, self._secret, algorithms=["HS256"],
                                options={"require": ["exp"], "verify_exp": False})
        except (jwt.InvalidTokenError, TypeError, ValueError):
            raise SelectionError("invalid_preview") from None
        if (claims.get("purpose") != "channel-faceit-preview"
                or claims.get("channel_id") != channel_id
                or claims.get("player_id") != player_id
                or type(claims.get("exp")) is not int):
            raise SelectionError("invalid_preview")
        if self._clock() >= claims["exp"]:
            raise SelectionError("preview_expired")
