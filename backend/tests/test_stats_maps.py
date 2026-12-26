from app.statistics.maps import POOL, breakdown


def test_map_window_and_coverage():
    start = 3_000_000
    rows = [{"map_id": "de_dust2", "finished_at": start - i,
             "rating": 1.66 if i < 14 else None} for i in range(16)]
    rows.extend({"map_id": "de_nuke", "finished_at": start - i} for i in range(26))
    rows.append({"map_id": "de_cache", "finished_at": start - 2592000})
    rows.append({"map_id": "de_cache", "finished_at": start - 2592001})
    maps = breakdown(rows, start, POOL, True)
    assert maps[0] == {"map_id": "de_dust2", "short_name": "DUS", "matches": 16,
                       "rating": {"value": 1.66, "count": 14}}
    assert maps[3]["matches"] == 1
    assert maps[1]["matches"] == 0
    assert breakdown(rows, start, POOL, False)[1]["matches"] is None
    assert breakdown(rows + [{"finished_at": start}], start, POOL, True)[1]["matches"] is None


def test_unknown_map_keeps_verified_rating_samples():
    rows = [{"map_id": "de_dust2", "finished_at": 10, "rating": 1.66}, {"finished_at": 9}]
    dust = breakdown(rows, 10, POOL, True)[0]
    assert dust["matches"] is None
    assert dust["rating"] == {"value": 1.66, "count": 1}
