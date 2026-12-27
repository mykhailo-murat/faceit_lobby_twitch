from fastapi.testclient import TestClient
from test_channel_acceptance import headers
from test_match_roster_api import app_for

from app.statistics.demo import DURATION_MS

BASE = "/api/v1/channels/a/historical-team-stats"
DEMO = BASE + "/demo"


def test_broadcaster_controls_channel_demo_without_faceit(tmp_path):
    app = app_for(tmp_path)
    now = 1_800_000_000_000
    owner = headers("a")
    viewer = headers("a", "viewer")
    with TestClient(app) as client:
        app.state.match_clock = lambda: now
        for method in ("GET", "PUT", "DELETE"):
            assert client.request(method, DEMO).status_code == 401
            assert client.request(method, DEMO, headers=viewer).status_code == 403
            assert client.request(method, DEMO, headers=headers("b")).status_code == 403
        assert client.get(DEMO, headers=owner).json() == {"expires_at_ms": None}
        status = client.put(DEMO, headers=owner)
        assert status.headers["cache-control"] == "no-store"
        assert status.json() == {"expires_at_ms": now + DURATION_MS}
        now += 1000
        assert client.put(DEMO, headers=owner).json() == status.json()
        pub = client.get(BASE, headers=viewer).json()
        assert pub["demo_expires_at_ms"] == status.json()["expires_at_ms"]
        assert client.get(BASE.replace("/a/", "/b/"), headers=headers("b", "viewer")).json() == {"state": "absent"}
        params = {key: pub[key] for key in ("generation", "link_token", "faceit_match_id")}
        for position in (1, 2):
            team = client.get(f"{BASE}/teams/{position}", headers=viewer, params=params).json()
            assert len(team["players"]) == 5
            assert all(player["metrics"]["kills"]["count"] == 30 for player in team["players"])
        assert client.get("/api/v1/channels/a/faceit-link", headers=owner).json() == {"link": None}

    with TestClient(app) as client:
        app.state.match_clock = lambda: now
        assert client.get(BASE, headers=viewer).json() == pub
        now = status.json()["expires_at_ms"]
        assert client.get(BASE, headers=viewer).json() == {"state": "absent"}
        assert client.get(BASE + "/teams/1", headers=viewer, params=params).status_code == 403
        client.put(DEMO, headers=owner)
        assert client.get(BASE + "/teams/1", headers=viewer, params=params).status_code == 403
        assert client.delete(DEMO, headers=owner).json() == {"expires_at_ms": None}
        assert client.get(BASE, headers=viewer).json() == {"state": "absent"}
