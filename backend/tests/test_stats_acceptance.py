import asyncio

from fastapi.testclient import TestClient
from test_channel_acceptance import headers
from test_match_acceptance import MatchFixture, details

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
        team = client.get(path + "/teams/1", params=params, headers=auth).json()
        assert len(team["players"]) == 5
        assert team["linked_faceit_player_id"] == "p1-0"
        assert team["players"][0]["metrics"]["wins"] == {"value": 100, "count": 1}
        assert team["players"][0]["maps"][0]["matches"] == 1
        assert client.get(path + "/teams/1", params=params, headers=headers("b", "viewer")).status_code == 403
        fixture.link(client, "a", "other")
        assert client.get(path, headers=auth).json() == {"state": "absent"}
        assert client.get(path + "/teams/1", params=params, headers=auth).status_code == 403
        assert client.get(path.replace("/a/", "/b/"), headers=headers("b", "viewer")).json()["state"] == "published"
