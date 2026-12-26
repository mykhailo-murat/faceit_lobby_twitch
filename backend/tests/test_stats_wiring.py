from fastapi.testclient import TestClient
from test_match_roster_api import app_for


def test_stats_admission_is_separate(tmp_path):
    app = app_for(tmp_path)
    with TestClient(app):
        assert app.state.stats_quota is not app.state.roster_quota
        assert app.state.match_scheduler.statistics is not None
