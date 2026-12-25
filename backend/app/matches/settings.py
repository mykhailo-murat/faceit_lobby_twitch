from dataclasses import dataclass, field
from os import getenv

from app.channels.settings import ChannelSettings


@dataclass(frozen=True)
class MatchSettings:
    webhook_token: str = field(default="", repr=False)
    provider_starts_per_minute: int = 30
    webhook_events_per_minute: int = 120
    roster_reads_per_minute: int = 300

    def __post_init__(self) -> None:
        for value, maximum in ((self.provider_starts_per_minute, 30),
                               (self.webhook_events_per_minute, 120),
                               (self.roster_reads_per_minute, 300)):
            if type(value) is not int or not 1 <= value <= maximum:
                raise ValueError("Invalid match admission limit")

    @classmethod
    def from_env(cls) -> "MatchSettings":
        return cls(
            webhook_token=getenv("FACEIT_LOBBY_WEBHOOK_TOKEN", ""),
            provider_starts_per_minute=_limit("FACEIT_LOBBY_PROVIDER_STARTS_PER_MINUTE", 30),
            webhook_events_per_minute=_limit("FACEIT_LOBBY_WEBHOOK_EVENTS_PER_MINUTE", 120),
            roster_reads_per_minute=_limit("FACEIT_LOBBY_ROSTER_READS_PER_MINUTE", 300),
        )

    def valid_webhook_token(self, channels: ChannelSettings, twitch_key: bytes | None) -> str | None:
        candidate = self.webhook_token
        try:
            encoded = candidate.encode("utf-8")
            aliases = (channels.twitch_secret.encode(), channels.preview_secret,
                       channels.faceit_key.encode(), twitch_key)
        except UnicodeError:
            return None
        if len(encoded) < 32 or not candidate.strip() or encoded in aliases:
            return None
        return candidate



def _limit(name: str, default: int) -> int:
    try:
        value = int(getenv(name, str(default)))
    except ValueError:
        return default
    return value if 1 <= value <= default else default
