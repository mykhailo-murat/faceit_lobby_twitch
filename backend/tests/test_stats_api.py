from fastapi.testclient import TestClient
from test_channel_acceptance import headers
from test_match_roster_api import app_for

PATH = "/api/v1/channels/a/historical-team-stats"


def test_stats_route_access(tmp_path):
    app = app_for(tmp_path)
    schema = app.openapi()
    for path in (PATH.replace("/a/", "/{channel_id}/"), PATH.replace("/a/", "/{channel_id}/") + "/teams/{team_position}"):
        operation = schema["paths"][path]["get"]
        assert operation["security"] == [{"BearerAuth": []}]
        assert set(operation["responses"]) == {"200", "401", "403", "429", "500", "503"}
    with TestClient(app) as client:
        auth = headers("a", "viewer")
        assert client.get(PATH, headers=auth).json() == {"state": "absent"}
        assert client.get(PATH).json()["code"] == "matches.invalid_token"
        assert client.get(PATH, headers=headers("b", "viewer")).status_code == 403
        assert client.get(PATH + "/teams/3", headers=auth).status_code == 403
        assert client.get(PATH + "/teams/1?generation=bad", headers=auth).status_code == 403
