from math import isfinite
from urllib.parse import quote

from app.integrations.faceit.client import FaceitClient, ProviderError
from app.statistics.history import page_complete
from app.statistics.maps import WINDOW_SECONDS
from app.statistics.schemas import avatar_url


def number(value):
    try:
        parsed = float(value)
    except (ValueError, TypeError, OverflowError):
        return None
    return parsed if isfinite(parsed) and parsed >= 0 and not isinstance(value, bool) else None


def count(value):
    n = number(value)
    return int(n) if n is not None and n.is_integer() and n <= 2**53 - 1 else None


def player_stats(data, player_id):
    rounds = data.get("rounds", [])
    if len(rounds) != 1:
        raise ValueError("Expected a single CS2 match result")
    rnd = rounds[0]
    players = [p for team in rnd["teams"] for p in team["players"] if p.get("player_id") == player_id]
    if len(players) != 1:
        raise ValueError("Player result unavailable")
    fields = players[0]["player_stats"]
    map_id = rnd["round_stats"].get("Map")
    result = {"map_id": map_id if isinstance(map_id, str) and map_id else None}
    for key, name in (("kills", "Kills"), ("deaths", "Deaths"), ("assists", "Assists")):
        result[key] = count(fields.get(name))
    for key, name in (("kd", "K/D Ratio"), ("kr", "K/R Ratio"), ("adr", "ADR")):
        result[key] = number(fields.get(name))
    for key, divisor in (("kd", result["deaths"]), ("kr", count(rnd["round_stats"].get("Rounds")))):
        if divisor == 0:
            result[key] = None
        elif result[key] is None and divisor and result["kills"] is not None:
            result[key] = result["kills"] / divisor
    if result["adr"] is None and (rounds_played := count(rnd["round_stats"].get("Rounds"))):
        damage = number(fields.get("Damage"))
        if damage is not None:
            result["adr"] = damage / rounds_played
    result["result"] = {"1": "W", "0": "L", "draw": "D", "tie": "D"}.get(str(fields.get("Result")).lower())
    return result


class FaceitHistory:
    def __init__(self, client: FaceitClient):
        self.client = client

    async def get(self, path, params=None):
        return await self.client._fetch(path, params, lambda data: data, match_verification=True)

    async def page(self, player, state):
        if state["pages"] >= 32:
            raise ValueError("History page budget exhausted")
        data = await self.get("/players/" + quote(player, safe="") + "/history", {
            "game": "cs2", "from": str(state["lower"]), "to": str(state["upper"]),
            "offset": str(state["offset"]), "limit": "100",
        })
        items = data["items"]
        if not isinstance(items, list) or len(items) > 100:
            raise ValueError("Invalid history page")
        for item in items:
            if not isinstance(item, dict) or not isinstance(item.get("status"), str) or not item.get("game_id"):
                raise ValueError("Incomplete history page")
            if item["status"].lower() != "finished" or item["game_id"] != "cs2":
                continue
            finished = item["finished_at"]
            match_id = item["match_id"]
            if type(finished) is not int or finished <= 0 or not isinstance(match_id, str) or not match_id:
                raise ValueError("Invalid history entry")
            if finished <= state["start"]:
                cached = state["rows"].get(match_id) or state.get("cached", {}).get(match_id)
                if not cached or cached["finished_at"] != finished:
                    cached = {"match_id": match_id, "finished_at": finished}
                state["rows"][match_id] = cached
        state["pages"] += 1
        page_complete(state, items)

    async def advance(self, player, state):
        stage = state["stage"]
        path = "/players/" + quote(player, safe="")
        if stage == "profile":
            data = await self.get(path)
            if data.get("player_id") != player:
                raise ValueError("Profile mismatch")
            game = data.get("games", {}).get("cs2", {})
            country = data.get("country")
            state["profile"] = {"avatar_url": avatar_url(data.get("avatar")),
                                "country": country if isinstance(country, str) and country.strip() else None,
                                "elo": count(game.get("faceit_elo")), "skill_level": count(game.get("skill_level"))}
            state["stage"] = "cs2"
        elif stage in ("cs2", "csgo"):
            try:
                data = await self.get(path + "/stats/" + stage)
                state["lifetime"][stage] = count(data.get("lifetime", {}).get("Matches"))
            except ProviderError as exc:
                if str(exc) != "profile_not_found":
                    raise
            state["stage"] = "csgo" if stage == "cs2" else "history"
        elif stage == "history":
            await self.page(player, state)
            if state["complete"]:
                state.pop("cached", None)
                rows = sorted(state["rows"].values(), key=lambda r: (r["finished_at"], r["match_id"]), reverse=True)
                state["pending"] = [r["match_id"] for i, r in enumerate(rows)
                                    if "map_id" not in r and
                                    (i < 30 or r["finished_at"] >= state["start"] - WINDOW_SECONDS)]
                state["stage"] = "stats" if state["pending"] else "done"
        elif stage == "stats":
            match_id = state["pending"][0]
            try:
                data = await self.get("/matches/" + quote(match_id, safe="") + "/stats")
                state["rows"][match_id].update(player_stats(data, player))
            except ProviderError as exc:
                if str(exc) != "profile_not_found":
                    raise
            except (KeyError, ValueError, TypeError, AttributeError):
                pass
            state["pending"].pop(0)
            if not state["pending"]:
                state["stage"] = "done"
