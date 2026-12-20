from dataclasses import dataclass, field
from os import getenv
from urllib.parse import urlsplit


def _permitted_origin(origin: str) -> bool:
    try:
        url = urlsplit(origin)
        host = url.hostname
        return bool(host and not url.username and not url.password and not (
            url.path or url.query or url.fragment or "*" in origin
        ) and (url.scheme == "https" or (
            url.scheme == "http" and host in {"localhost", "127.0.0.1", "::1"}
        )))
    except ValueError:
        return False


@dataclass(frozen=True)
class ChannelSettings:
    twitch_secret: str = field(default="", repr=False)
    preview_secret: bytes = field(default=b"", repr=False)
    faceit_key: str = field(default="", repr=False)
    allowed_origins: tuple[str, ...] = ()

    @classmethod
    def from_env(cls) -> "ChannelSettings":
        return cls(
            twitch_secret=getenv("TWITCH_EXTENSION_SECRET", ""),
            preview_secret=getenv("FACEIT_LOBBY_PREVIEW_SECRET", "").encode(),
            faceit_key=getenv("FACEIT_API_KEY", ""),
            allowed_origins=tuple(
                origin.strip() for origin in getenv("FACEIT_LOBBY_CORS_ORIGINS", "").split(",")
                if origin.strip()
            ),
        )

    @property
    def cors_origins(self) -> tuple[str, ...]:
        return tuple(origin for origin in self.allowed_origins if _permitted_origin(origin))
