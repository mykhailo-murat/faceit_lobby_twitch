from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class RosterPlayer:
    player_id: str
    nickname: str


@dataclass(frozen=True)
class RosterTeam:
    name: str | None
    players: tuple[RosterPlayer, ...]


@dataclass(frozen=True)
class MatchDetails:
    kind: Literal["preparing", "eligible", "terminal", "contradictory", "unsuccessful"]
    started_at: int | None = None
    teams: tuple[RosterTeam, ...] = ()
    reason: str | None = None
    retry_after: int | None = None
    participant_ids: tuple[str, ...] = ()
    membership_complete: bool = False


def valid_text(value: object) -> bool:
    if not isinstance(value, str) or not value.strip():
        return False
    try:
        value.encode("utf-8")
    except UnicodeError:
        return False
    return True


def _membership_hints(teams: object) -> tuple[tuple[str, ...], bool]:
    if not isinstance(teams, dict):
        return (), False
    ids = {}
    complete = set(teams) == {"faction1", "faction2"}
    for faction in ("faction1", "faction2"):
        team = teams.get(faction)
        roster = team.get("roster") if isinstance(team, dict) else None
        if not isinstance(roster, list):
            complete = False
            continue
        if len(roster) != 5:
            complete = False
        for player in roster:
            player_id = player.get("player_id") if isinstance(player, dict) else None
            if valid_text(player_id) and len(player_id) <= 256:
                ids[player_id] = None
    return tuple(ids), complete and len(ids) == 10


def parse_match_details(data: object, expected: str) -> MatchDetails:
    if not isinstance(data, dict) or data.get("match_id") != expected:
        return MatchDetails("unsuccessful", reason="match_id_mismatch")
    status = data.get("status")
    if status in ("FINISHED", "CANCELLED", "ABORTED"):
        if data.get("game") != "cs2" or data.get("competition_type") != "matchmaking":
            return MatchDetails("terminal", reason=status.lower())
        hints, complete = _membership_hints(data.get("teams"))
        started_at = data.get("started_at")
        reliable_start = type(started_at) is int and 0 < started_at <= 9223372036854775807
        return MatchDetails("terminal", reason=status.lower(),
                            started_at=started_at if reliable_start else None,
                            participant_ids=hints, membership_complete=complete)
    if data.get("game") != "cs2" or data.get("competition_type") != "matchmaking":
        return MatchDetails("unsuccessful", reason="unsupported_scope")
    hints, complete = _membership_hints(data.get("teams"))
    if status in ("CREATED", "CONFIGURING", "READY"):
        return MatchDetails("preparing", participant_ids=hints, membership_complete=complete)
    if status != "ONGOING":
        return MatchDetails("unsuccessful", reason="unknown_status")

    teams = data.get("teams")
    normalized = []
    seen = set()
    if not isinstance(teams, dict) or set(teams) != {"faction1", "faction2"}:
        return MatchDetails("contradictory", reason="invalid_roster",
                                participant_ids=hints, membership_complete=complete)
    for faction in ("faction1", "faction2"):
        team = teams.get(faction)
        roster = team.get("roster") if isinstance(team, dict) else None
        if not isinstance(roster, list) or len(roster) != 5:
            return MatchDetails("contradictory", reason="invalid_roster",
                                participant_ids=hints, membership_complete=complete)
        players = []
        for player in roster:
            player_id = player.get("player_id") if isinstance(player, dict) else None
            nickname = player.get("nickname") if isinstance(player, dict) else None
            if not valid_text(player_id) or not valid_text(nickname) or player_id in seen:
                return MatchDetails("contradictory", reason="invalid_roster",
                                participant_ids=hints, membership_complete=complete)
            seen.add(player_id)
            players.append(RosterPlayer(player_id, nickname))
        name = team.get("name")
        normalized.append(RosterTeam(name if valid_text(name) else None, tuple(players)))
    started_at = data.get("started_at")
    if type(started_at) is not int or not 0 < started_at <= 9223372036854775807:
        return MatchDetails("unsuccessful", reason="invalid_start",
                            participant_ids=hints, membership_complete=complete)
    return MatchDetails("eligible", started_at, tuple(normalized))
