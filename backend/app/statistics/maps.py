from app.statistics.recent import average

POOL_VERSION = "2026-12-26"
POOL = (
    ("de_dust2", "DUS"), ("de_inferno", "INF"), ("de_ancient", "ANC"), ("de_cache", "CAC"),
    ("de_mirage", "MIR"), ("de_nuke", "NUK"), ("de_anubis", "ANU"), ("de_vertigo", "VER"),
)
WINDOW_SECONDS = 30 * 86400


def breakdown(rows, start, pool, complete):
    result = []
    window = [row for row in rows if start - WINDOW_SECONDS <= row["finished_at"] <= start]
    known_counts = complete and all(row.get("map_id") for row in window)
    for map_id, name in pool:
        matches = [row for row in window if row.get("map_id") == map_id]
        ratings = [row.get("rating") for row in matches]
        # A missing map can change any total, but cannot invalidate verified ratings.
        known_sample = complete and (known_counts or any(value is not None for value in ratings))
        result.append({"map_id": map_id, "short_name": name, "matches": len(matches) if known_counts else None,
                       "rating": average(ratings, known_sample)})
    return result
