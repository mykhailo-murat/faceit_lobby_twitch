from math import isfinite
from statistics import fmean

FIELDS = ("wins", "rating", "swing", "kills", "deaths", "assists", "kd", "kr", "adr")


def average(values, known=True):
    if not known:
        return {"value": None, "count": None}
    samples = [v for v in values if type(v) in (int, float) and isfinite(v)]
    return {"value": fmean(samples) if samples else None, "count": len(samples)}


def summarize(rows, complete):
    unique = {row["match_id"]: row for row in rows}
    window = sorted(unique.values(), key=lambda row: (row["finished_at"], row["match_id"]))[-30:]
    recent = [row.get("result") for row in window[-5:]] if complete else []
    metrics = {key: average((row.get(key) for row in window), complete) for key in FIELDS}
    metrics["wins"] = average(
        (100 if row["result"] == "W" else 0 for row in window if row.get("result") in ("W", "L", "D")),
        complete,
    )
    return recent, metrics
