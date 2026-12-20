import asyncio
import json
import math
from dataclasses import dataclass
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from urllib.parse import quote, urlsplit

import httpx


class ProviderError(Exception):
    def __init__(self, code: str, retry_after: int | None = None) -> None:
        super().__init__(code)
        self.retry_after = retry_after


@dataclass(frozen=True)
class VerifiedProfile:
    player_id: str
    nickname: str
    profile_url: str
    cs2_eligible: bool


def _retry_interval(value: str | None) -> int | None:
    if not value:
        return None
    try:
        if value.isascii() and value.isdigit():
            return int(value)
        date = parsedate_to_datetime(value)
        if date.tzinfo is None:
            return None
        return max(0, math.ceil((date - datetime.now(UTC)).total_seconds()))
    except (ValueError, TypeError, OverflowError):
        return None


def _nonempty(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _parse_profile(data: object, expected: str | None) -> VerifiedProfile:
    if not isinstance(data, dict):
        raise ProviderError("provider_invalid_response")
    player = data.get("player_id")
    nickname = data.get("nickname")
    url = data.get("faceit_url")
    games = data.get("games", {})
    if not all(_nonempty(field) for field in (player, nickname, url)) or not isinstance(games, dict):
        raise ProviderError("provider_invalid_response")
    if expected is not None and player != expected:
        raise ProviderError("player_id_mismatch")
    url = url.replace("{lang}", "en")
    try:
        parsed = urlsplit(url)
        if (parsed.scheme != "https" or parsed.netloc.lower() not in {"faceit.com", "www.faceit.com"}
                or "/players/" not in parsed.path or not parsed.path.split("/players/", 1)[1]
                or parsed.query or parsed.fragment or any(c.isspace() for c in url)):
            raise ValueError("invalid profile URL")
    except ValueError:
        raise ProviderError("provider_invalid_response") from None
    cs2 = games.get("cs2")
    if cs2 is not None and not isinstance(cs2, dict):
        raise ProviderError("provider_invalid_response")
    eligible = isinstance(cs2, dict) and _nonempty(cs2.get("game_player_id"))
    return VerifiedProfile(player, nickname, url, eligible)


class FaceitClient:
    def __init__(self, http: httpx.AsyncClient, api_key: str,
                 base_url: str = "https://open.faceit.com/data/v4", deadline: float = 9.9) -> None:
        self._http = http
        self._api_key = api_key
        self._base_url = base_url.rstrip("/")
        # Leave time for cancellation and error delivery within the ten-second SLA.
        self._deadline = deadline

    async def lookup(self, nickname: str) -> VerifiedProfile:
        return await self._fetch("/players", {"nickname": nickname}, None)

    async def revalidate(self, player_id: str) -> VerifiedProfile:
        return await self._fetch("/players/" + quote(player_id, safe=""), None, player_id)

    async def _fetch(self, path: str, params: dict[str, str] | None,
                     expected: str | None) -> VerifiedProfile:
        try:
            async with asyncio.timeout(self._deadline):
                async with self._http.stream(
                    "GET", self._base_url + path, params=params,
                    headers={"Authorization": "Bearer " + self._api_key, "Accept": "application/json"},
                    timeout=self._deadline, follow_redirects=False,
                ) as response:
                    code = response.status_code
                    if code == 404:
                        raise ProviderError("profile_not_found")
                    if code == 400 and expected is None:
                        raise ProviderError("invalid_nickname")
                    if code == 429:
                        raise ProviderError("provider_rate_limited",
                                            _retry_interval(response.headers.get("Retry-After")))
                    if code >= 500 or code in (401, 403):
                        raise ProviderError("provider_unavailable")
                    if code != 200:
                        raise ProviderError("provider_invalid_response")
                    body = bytearray()
                    async for chunk in response.aiter_bytes():
                        if len(body) + len(chunk) > 262144:
                            raise ProviderError("provider_invalid_response")
                        body.extend(chunk)
                    try:
                        return _parse_profile(json.loads(body), expected)
                    except (ValueError, UnicodeError, RecursionError):
                        raise ProviderError("provider_invalid_response") from None
        except (TimeoutError, httpx.TimeoutException):
            raise ProviderError("provider_timeout") from None
        except httpx.DecodingError:
            raise ProviderError("provider_invalid_response") from None
        except httpx.RequestError:
            raise ProviderError("provider_unavailable") from None
