"""Validate authenticated FACEIT envelopes without trusting participant hints as rosters."""

import hashlib
import json
import re
from dataclasses import dataclass
from datetime import UTC, datetime

from app.integrations.faceit.match_details import valid_text

DISCOVERY_EVENTS = (
    "match_object_created", "match_status_configuring", "match_status_ready",
)
TERMINAL_EVENTS = {
    "match_status_finished": "finished",
    "match_status_cancelled": "cancelled",
    "match_status_aborted": "aborted",
}
SUPPORTED_EVENTS = (*DISCOVERY_EVENTS, *TERMINAL_EVENTS)


@dataclass(frozen=True)
class Notification:
    event_key: str
    match_id: str
    event_type: str
    source_event_id: str | None
    source_timestamp_ms: int | None
    participant_ids: tuple[str, ...]
    terminal_state: str | None


def _timestamp(value: object) -> int:
    if not isinstance(value, str) or re.fullmatch(
        r"\d{4}-\d{2}-\d{2}[Tt]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:[Zz]|[+-](?:[01]\d|2[0-3]):[0-5]\d)", value,
    ) is None:
        raise ValueError("invalid timestamp")
    parsed = datetime.fromisoformat(value.replace("z", "Z"))
    delta = parsed - datetime(1970, 1, 1, tzinfo=UTC)
    return delta.days * 86_400_000 + delta.seconds * 1000 + delta.microseconds // 1000


def _participant_hints(payload: dict) -> tuple[str, ...]:
    teams = payload.get("teams")
    if not isinstance(teams, list):
        return ()
    ids = {}
    for team in teams:
        roster = team.get("roster") if isinstance(team, dict) else None
        if not isinstance(roster, list):
            continue
        for player in roster:
            player_id = player.get("id") if isinstance(player, dict) else None
            if valid_text(player_id) and len(player_id) <= 256:
                ids[player_id] = None
    return tuple(ids)


def normalize_notification(data: object) -> Notification | None:
    if not isinstance(data, dict) or not valid_text(data.get("event")):
        raise ValueError("invalid event")
    event = data["event"]
    if event not in SUPPORTED_EVENTS:
        return None

    payload = data.get("payload")
    match_id = payload.get("id") if isinstance(payload, dict) else None
    if not valid_text(match_id) or len(match_id) > 256:
        raise ValueError("invalid match identity")

    for field in ("event_id", "transaction_id"):
        if field in data and not valid_text(data[field]):
            raise ValueError("invalid event metadata")
    for field in ("retry_count", "version"):
        if field in data and (type(data[field]) is not int or data[field] < 0):
            raise ValueError("invalid event metadata")
    source_id = data.get("event_id")
    source_time = _timestamp(data["timestamp"]) if "timestamp" in data else None
    if source_id is not None:
        identity = ("event_id", source_id)
    elif source_time is not None:
        identity = ("timestamp", source_time)
    else:
        identity = ("match_type",)
    canonical = json.dumps((match_id, event, identity), ensure_ascii=True, separators=(",", ":"))
    key = hashlib.sha256(canonical.encode("ascii")).hexdigest()
    return Notification(key, match_id, event, source_id, source_time, _participant_hints(payload),
                        TERMINAL_EVENTS.get(event))
