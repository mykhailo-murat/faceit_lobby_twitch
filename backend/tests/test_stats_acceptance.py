import asyncio
import time
from threading import Event

import httpx
from fastapi.testclient import TestClient
from test_channel_acceptance import SETTINGS, headers
from test_match_acceptance import MatchFixture, details
from test_match_webhook_api import TOKEN

from app.main import create_app
from app.matches.settings import MatchSettings
from app.statistics.models import PlayerStats
from app.statistics.work import claim
from app.statistics.worker import process


class History:
    async def advance(self, player_id, state):
        state.update(stage="done", complete=True, rows={
            "old": {"match_id": "old", "finished_at": 30, "result": "W", "kills": 12,
                    "deaths": 8, "assists": 4, "kd": 1.5, "kr": 0.6, "adr": 80, "map_id": "de_dust2"}
        })


def test_confirm_publish_restart_and_relink(tmp_path):
    fixture = MatchFixture(tmp_path)
    fixture.responses["m"] = details(match_id="m", started_at=42)
    path = "/api/v1/channels/a/historical-team-stats"
    auth = headers("a", "viewer")
    app = fixture.app()
    with TestClient(app) as client:
        app.state.match_scheduler.statistics = None
        fixture.link(client, "a", "p1-0")
        fixture.link(client, "b", "p2-0")
        fixture.notify(client)
        fixture.wait_roster(client, lambda state: state["state"] == "available")
        assert client.get(path, headers=auth).json()["state"] == "loading"
        for _ in range(10):
            job = claim(app.state.session_factory, fixture.now)
            asyncio.run(process(app.state.session_factory, job, History(), lambda: fixture.now))
        pub = client.get(path, headers=auth).json()
        assert pub["state"] == "published"
        params = {k: pub[k] for k in ("faceit_match_id", "generation", "link_token")}
        fixture.notify(client, "match_status_finished")
        assert fixture.roster(client)["roster"] is None
    with TestClient(fixture.app()) as client:
        assert client.get(path, headers=auth).json() == pub
        # A snapshot created before URL validation may already contain a malformed avatar.
        with client.app.state.session_factory.begin() as session:
            session.get(PlayerStats, ("m", "p1-0")).avatar_url = "https://"
        team = client.get(path + "/teams/1", params=params, headers=auth).json()
        assert team["players"][0]["avatar_url"] is None
        assert len(team["players"]) == 5
        assert team["linked_faceit_player_id"] == "p1-0"
        assert team["players"][0]["metrics"]["wins"] == {"value": 100, "count": 1}
        assert team["players"][0]["maps"][0]["matches"] == 1
        assert client.get(path + "/teams/1", params=params, headers=headers("b", "viewer")).status_code == 403
        fixture.link(client, "a", "other")
        assert client.get(path, headers=auth).json() == {"state": "absent"}
        assert client.get(path + "/teams/1", params=params, headers=auth).status_code == 403
        assert client.get(path.replace("/a/", "/b/"), headers=headers("b", "viewer")).json()["state"] == "published"


class ScheduledHistory(MatchFixture):
    def __init__(self, tmp_path):
        super().__init__(tmp_path)
        self.start = 3_000_000
        self.responses["m"] = details(match_id="m", started_at=self.start)
        self.history_gate = Event()
        self.monotonic = 0

    def admission_clock(self):
        self.monotonic += 60_000
        return self.monotonic

    def app(self):
        return create_app(self.url, channel_settings=SETTINGS, match_settings=MatchSettings(webhook_token=TOKEN),
                          provider_transport=httpx.MockTransport(self.provider), match_clock=lambda: self.now,
                          admission_clock=self.admission_clock)

    async def provider(self, request):
        parts = request.url.path.split("/")
        if parts[-2] == "stats":
            return httpx.Response(200, json={"lifetime": {"Matches": "100"}})
        if parts[-1] == "history":
            while not self.history_gate.is_set():
                await asyncio.sleep(0.01)
            player = parts[-2]
            size = {"p1-0": 42, "p1-1": 12}.get(player, 0)
            items = [{"game_id": "cs2", "status": "FINISHED", "match_id": f"{player}_{i}",
                      "finished_at": self.start - i} for i in range(size)]
            if player == "p1-1":
                if request.url.params["offset"] == "100":
                    return httpx.Response(200, json={"items": [{}]})
                items.extend([{"game_id": "cs2", "status": "ONGOING"}] * 88)
            return httpx.Response(200, json={"items": items})
        if parts[-1] == "stats":
            player, index = parts[-2].split("_")
            i = int(index)
            fields = {"Kills": str(i), "Deaths": "10", "Assists": "2", "ADR": "80",
                      "Result": str(i % 2), "K/D Ratio": str(i / 10), "K/R Ratio": str(i / 30)}
            return httpx.Response(200, json={"rounds": [{
                "round_stats": {"Map": "de_dust2" if i < 16 else "de_nuke"},
                "teams": [{"players": [{"player_id": player, "player_stats": fields}]}],
            }]})
        return await super().provider(request)


def test_scheduler_collects_both_windows_and_retains_cancelled_match(tmp_path):
    fixture = ScheduledHistory(tmp_path)
    path = "/api/v1/channels/a/historical-team-stats"
    auth = headers("a", "viewer")
    with TestClient(fixture.app()) as client:
        fixture.link(client, "a", "p1-0")
        fixture.notify(client)
        fixture.wait_roster(client, lambda state: state["state"] == "available")
        assert client.get(path, headers=auth).json()["state"] == "loading"
        fixture.history_gate.set()
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            pub = client.get(path, headers=auth).json()
            if pub["state"] == "published":
                break
            time.sleep(0.05)
        assert pub["state"] == "published"
        params = {key: pub[key] for key in ("faceit_match_id", "generation", "link_token")}
        team = client.get(path + "/teams/1", headers=auth, params=params).json()
        full, interrupted = team["players"][:2]
        assert full["metrics"]["kills"] == {"value": 14.5, "count": 30}
        assert full["recent"] == ["L", "W", "L", "W", "L"]
        assert full["maps"][0]["matches"] == 16
        assert full["maps"][5]["matches"] == 26
        assert interrupted["metrics"]["kills"] == {"value": None, "count": None}
        assert interrupted["maps"][0]["matches"] is None
        assert interrupted["lifetime"] == {"cs2": 100, "csgo": 100}
        demo = path + "/demo"
        assert client.put(demo, headers=headers("a")).status_code == 200
        assert "demo_expires_at_ms" in client.get(path, headers=auth).json()
        assert client.get(path + "/teams/1", headers=auth, params=params).status_code == 403
        assert client.delete(demo, headers=headers("a")).status_code == 200
        assert client.get(path + "/teams/1", headers=auth, params=params).json() == team
        fixture.notify(client, "match_status_aborted")
        assert client.get(path, headers=auth).json() == pub
        assert client.get(path + "/teams/1", headers=auth, params=params).json() == team
        fixture.responses["next"] = details(match_id="next", started_at=fixture.start + 100)
        fixture.history_gate.clear()
        fixture.notify(client, match_id="next")
        fixture.wait_roster(client, lambda state: (state["roster"] or {}).get("faceit_match_id") == "next")
        assert client.get(path, headers=auth).json()["state"] == "loading"
        assert client.get(path + "/teams/1", headers=auth, params=params).status_code == 403
