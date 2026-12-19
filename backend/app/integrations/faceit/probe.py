"""Record observations from the official FACEIT API during real matches."""

import argparse
import json
import os
import time
from datetime import UTC, datetime
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[4]
API_URL = "https://open.faceit.com/data/v4"
TERMINAL = {"finished", "cancelled", "aborted"}


def load_key():
    key = os.environ.get("FACEIT_API_KEY", "").strip()
    if key:
        return key
    env_file = ROOT / ".env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8-sig").splitlines():
            name, _, value = line.partition("=")
            if name.strip() == "FACEIT_API_KEY":
                return value.strip().strip("\"'")
    return ""


def get_json(path, key):
    request = Request(f"{API_URL}{path}", headers={"Authorization": f"Bearer {key}"})
    try:
        with urlopen(request, timeout=15) as response:
            return response.status, json.load(response)
    except HTTPError as error:
        return error.code, None
    except (URLError, TimeoutError, OSError, ValueError):
        return None, None


def record(log, event, **data):
    observation = {"observed_at": datetime.now(UTC).isoformat(), "event": event, **data}
    log.write(json.dumps(observation, ensure_ascii=False) + "\n")
    log.flush()


def history_entry(match):
    return {
        field: match.get(field)
        for field in (
            "match_id", "status", "started_at", "finished_at", "competition_id", "competition_type",
            "competition_name", "match_type",
        )
    }


def inspect_match(log, key, match_id):
    match_status, match = get_json(f"/matches/{match_id}", key)
    if not isinstance(match, dict):
        record(log, "match", match_id=match_id, http_status=match_status)
        return False, match_status == 429

    teams = {
        team_id: [
            {"player_id": player.get("player_id"), "nickname": player.get("nickname")}
            for player in team.get("roster") or []
        ]
        for team_id, team in (match.get("teams") or {}).items()
    }
    record(
        log, "match", http_status=match_status, **history_entry(match),
        configured_at=match.get("configured_at"), teams=teams,
        results=match.get("results"),
    )

    stats_status, stats = get_json(f"/matches/{match_id}/stats", key)
    rounds = (stats.get("rounds") or []) if isinstance(stats, dict) else []
    player_records = [
        player
        for round_data in rounds
        for team in (round_data.get("teams") or [])
        for player in (team.get("players") or [])
    ]
    stats_players = sum(bool(player.get("player_stats")) for player in player_records)
    record(
        log, "stats", match_id=match_id, http_status=stats_status,
        match_status=match.get("status"), player_records=len(player_records),
        players_with_stats=stats_players, rounds=rounds,
    )
    roster_counts = [len(roster) for roster in teams.values()]
    print(
        f"{datetime.now(UTC).isoformat()} {match_id} {match.get('status')} "
        f"rosters={roster_counts} stats_http={stats_status} players_with_stats={stats_players}",
        flush=True,
    )
    normalized_status = str(match.get("status")).lower()
    complete = normalized_status in TERMINAL and (stats_players > 0 or normalized_status != "finished")
    return complete, stats_status == 429


def monitor(log, key, player_id, interval, duration, match_id):
    known = None
    pending = set()
    if match_id:
        pending.add(match_id)
    started = time.monotonic()
    while True:
        status, history = get_json(f"/players/{player_id}/history?game=cs2&limit=10", key)
        backoff = status == 429
        if isinstance(history, dict):
            entries = sorted(
                (history_entry(match) for match in (history.get("items") or [])),
                key=lambda entry: entry.get("started_at") or 0,
                reverse=True,
            )
            ids = {entry["match_id"] for entry in entries if entry.get("match_id")}
            first_seen = ids - known if known is not None else set()
            record(log, "history", http_status=status, entries=entries, first_seen=sorted(first_seen))
            if known is None and entries and entries[0].get("match_id"):
                pending.add(entries[0]["match_id"])
            pending.update(first_seen)
            pending.update(
                entry["match_id"] for entry in entries
                if entry.get("match_id") and str(entry.get("status")).lower() not in TERMINAL
            )
            known = ids if known is None else known | ids
            latest = entries[0] if entries else {}
            print(f"{datetime.now(UTC).isoformat()} history newest={latest.get('match_id')} "
                  f"status={latest.get('status')} new={len(first_seen)}", flush=True)
        else:
            record(log, "history", http_status=status)
            if status in (401, 403):
                raise SystemExit("FACEIT rejected player history access.")

        if not backoff:
            for pending_id in sorted(pending):
                finished, rate_limited = inspect_match(log, key, pending_id)
                if finished:
                    pending.remove(pending_id)
                if rate_limited:
                    backoff = True
                    break

        remaining = duration - (time.monotonic() - started)
        if remaining <= 0:
            break
        time.sleep(min(remaining, max(interval, 60) if backoff else interval))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("nickname")
    parser.add_argument("--interval", type=int, default=20, help="Seconds between history polls")
    parser.add_argument("--duration", type=int, default=3600, help="Seconds to monitor (0 = one sample)")
    parser.add_argument("--match-id", help="Optional independently observed match ID for comparison")
    parser.add_argument("--output", type=Path, help="Path to the JSON Lines observation log")
    args = parser.parse_args()
    if args.interval < 5 or args.duration < 0:
        parser.error("interval must be at least 5 seconds and duration cannot be negative")
    key = load_key()
    if not key:
        raise SystemExit("FACEIT_API_KEY is missing from the environment or .env.")
    query = urlencode({"nickname": args.nickname, "game": "cs2"})
    status, player = get_json(f"/players?{query}", key)
    if not isinstance(player, dict) or not player.get("player_id"):
        raise SystemExit(f"FACEIT player lookup failed (HTTP {status}).")
    output = args.output or ROOT / ".faceit-probe" / f"{datetime.now(UTC):%Y%m%dT%H%M%SZ}.jsonl"
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("a", encoding="utf-8") as log:
        record(log, "start", nickname=player.get("nickname"), player_id=player["player_id"],
               duration_seconds=args.duration, interval_seconds=args.interval)
        print(f"Monitoring {player.get('nickname')} -> {output}", flush=True)
        try:
            monitor(log, key, player["player_id"], args.interval, args.duration, args.match_id)
        except KeyboardInterrupt:
            record(log, "stop", reason="interrupted")
        else:
            record(log, "stop", reason="duration elapsed")


if __name__ == "__main__":
    main()
