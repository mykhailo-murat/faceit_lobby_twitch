import asyncio
import json
import math
import re
from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from urllib.parse import quote, unquote, urlsplit, urlunsplit

import httpx

from app.integrations.faceit.match_details import (
    MatchDetails,
    parse_match_details,
    valid_text,
)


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


_nonempty = valid_text


def normalize_profile_url(value: str) -> str:
    """Return a canonical HTTPS URL that resolves to a single FACEIT player profile."""
    url = value.replace("{lang}", "en")
    if not _nonempty(url) or any(c.isspace() or ord(c) < 32 or ord(c) == 127 for c in url):
        raise ValueError("invalid profile URL")
    parsed = urlsplit(url)
    match = re.fullmatch(r"(?:/[A-Za-z0-9-]+)?/players/([A-Za-z0-9._~!$&'()*+,;=:@%-]+)/?", parsed.path)
    if (parsed.scheme != "https" or parsed.netloc.lower() not in {"faceit.com", "www.faceit.com"}
            or parsed.query or parsed.fragment or match is None
            or re.search(r"%(?![0-9A-Fa-f]{2})", parsed.path)):
        raise ValueError("invalid profile URL")
    player_segment = unquote(match.group(1), errors="strict")
    if (player_segment in {".", ".."} or not player_segment
            or any(c in "/\\" or c.isspace() or ord(c) < 32 or ord(c) == 127 for c in player_segment)):
        raise ValueError("invalid profile URL")
    return urlunsplit((parsed.scheme, parsed.netloc.lower(), parsed.path, "", ""))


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
    try:
        url = normalize_profile_url(url)
    except ValueError:
        raise ProviderError("provider_invalid_response") from None
    cs2 = games.get("cs2")
    if cs2 is not None and not isinstance(cs2, dict):
        raise ProviderError("provider_invalid_response")
    game_id = cs2.get("game_player_id") if isinstance(cs2, dict) else None
    if isinstance(cs2, dict) and "game_player_id" in cs2:
        if not isinstance(game_id, str):
            raise ProviderError("provider_invalid_response")
        try:
            game_id.encode("utf-8")
        except UnicodeError:
            raise ProviderError("provider_invalid_response") from None
    eligible = _nonempty(game_id)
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
        return await self._fetch("/players", {"nickname": nickname},
                                 lambda data: _parse_profile(data, None), lookup=True)

    async def revalidate(self, player_id: str) -> VerifiedProfile:
        return await self._fetch("/players/" + quote(player_id, safe=""), None,
                                 lambda data: _parse_profile(data, player_id))

    async def verify_match(self, match_id: str) -> MatchDetails:
        if not valid_text(match_id) or match_id in (".", ".."):
            return MatchDetails("unsuccessful", reason="invalid_match_id")
        try:
            return await self._fetch("/matches/" + quote(match_id, safe=""), None,
                                     lambda data: parse_match_details(data, match_id),
                                     match_verification=True)
        except ProviderError as error:
            return MatchDetails("unsuccessful", reason=str(error), retry_after=error.retry_after)

    async def _fetch[T](self, path: str, params: dict[str, str] | None,
                        parse: Callable[[object], T], *, lookup: bool = False,
                        match_verification: bool = False) -> T:
        retry_after = None
        try:
            async with asyncio.timeout(self._deadline):
                async with self._http.stream(
                    "GET", self._base_url + path, params=params,
                    headers={"Authorization": "Bearer " + self._api_key, "Accept": "application/json"},
                    timeout=self._deadline, follow_redirects=False,
                ) as response:
                    code = response.status_code
                    retry_after = (_retry_interval(response.headers.get("Retry-After"))
                                   if match_verification or code == 429 else None)
                    if code == 404:
                        raise ProviderError("profile_not_found", retry_after)
                    if code == 400 and lookup:
                        raise ProviderError("invalid_nickname")
                    if code == 429:
                        raise ProviderError("provider_rate_limited", retry_after)
                    if code >= 500 or code in (401, 403):
                        raise ProviderError("provider_unavailable", retry_after)
                    if code != 200:
                        raise ProviderError("provider_invalid_response", retry_after)
                    body = bytearray()
                    async for chunk in response.aiter_bytes():
                        if len(body) + len(chunk) > 262144:
                            raise ProviderError("provider_invalid_response", retry_after)
                        body.extend(chunk)
                    try:
                        result = parse(json.loads(body))
                    except (ValueError, UnicodeError, RecursionError):
                        raise ProviderError("provider_invalid_response", retry_after) from None
                    if isinstance(result, MatchDetails) and result.kind == "unsuccessful" and retry_after is not None:
                        return replace(result, retry_after=retry_after)
                    return result
        except (TimeoutError, httpx.TimeoutException):
            raise ProviderError("provider_timeout", retry_after) from None
        except httpx.DecodingError:
            raise ProviderError("provider_invalid_response", retry_after) from None
        except httpx.RequestError:
            raise ProviderError("provider_unavailable", retry_after) from None
