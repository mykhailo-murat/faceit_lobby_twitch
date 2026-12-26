from app.statistics.recent import average

POOL_VERSION = "2026-12-26"
POOL = (
    ("de_dust2", "DUS"), ("de_inferno", "INF"), ("de_ancient", "ANC"), ("de_cache", "CAC"),
    ("de_mirage", "MIR"), ("de_nuke", "NUK"), ("de_anubis", "ANU"), ("de_vertigo", "VER"),
)
WINDOW_SECONDS = 30 * 86400


def breakdown(rows, start, pool, complete):
    result = []
    complete = complete and all(row.get("map_id") for row in rows
                                if start - WINDOW_SECONDS <= row["finished_at"] <= start)
    for map_id, name in pool:
        matches = [row for row in rows if row.get("map_id") == map_id
                   and start - WINDOW_SECONDS <= row["finished_at"] <= start]
        result.append({"map_id": map_id, "short_name": name, "matches": len(matches) if complete else None,
                       "rating": average((row.get("rating") for row in matches), complete)})
    return result
