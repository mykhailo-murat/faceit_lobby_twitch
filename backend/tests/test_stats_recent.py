from app.statistics.recent import summarize


def test_distinct_windows_and_independent_samples():
    rows = [{"match_id": str(i), "finished_at": i, "result": "W", "kills": i,
             "deaths": 0, "kd": None, "kr": 1, "adr": 90} for i in range(1, 32)]
    rows[-1]["result"] = None
    rows[-1]["kills"] = None
    recent, metrics = summarize(rows + [rows[-1]], True)
    assert recent == ["W", "W", "W", "W", None]
    assert metrics["kills"] == {"value": 16, "count": 29}
    assert metrics["wins"] == {"value": 100, "count": 29}
    assert metrics["kd"] == {"value": None, "count": 0}
    assert metrics["deaths"] == {"value": 0, "count": 30}
    assert summarize(rows[:12], True)[1]["adr"]["count"] == 12
    assert summarize(rows[:12], False)[1]["adr"]["value"] is None
    assert summarize(rows[:2], True)[0] == ["W", "W"]
