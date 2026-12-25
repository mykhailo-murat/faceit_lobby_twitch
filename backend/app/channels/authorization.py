from app.shared.authorization import AuthorizationError as AuthorizationError
from app.shared.authorization import TwitchClaimsVerifier


class TwitchAuthorization(TwitchClaimsVerifier):
    """Apply the channel-owner policy and the independent roster-read policy."""

    def verify(self, token: str | None, requested_channel: str) -> str:
        return self.verify_role(token, requested_channel, ("broadcaster",))

    def verify_roster(self, token: str | None, requested_channel: str) -> str:
        return self.verify_role(token, requested_channel, ("viewer", "moderator", "broadcaster"))
