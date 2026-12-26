from typing import Protocol

from app.statistics.maps import WINDOW_SECONDS


class HistoryPort(Protocol):
    async def advance(self, player_id: str, state: dict) -> None: ...


def new_progress(start: int) -> dict:
    return {"start": start, "rows": {}, "complete": False, "offset": 0, "upper": start,
            "lower": 0, "ranges": [], "pages": 0, "stage": "profile",
            "lifetime": {"cs2": None, "csgo": None}, "profile": {}}


def page_complete(state, items):
    if len(items) < 100:
        if state["ranges"]:
            state["lower"], state["upper"] = state["ranges"].pop()
            state["offset"] = 0
            return
        state["complete"] = True
    elif state["offset"] >= 1000:
        low, high = state["lower"], state["upper"]
        if low == high:
            raise ValueError("History range exceeds provider limit")
        mid = (low + high) // 2
        state["ranges"].append([low, mid])
        state.update(lower=mid + 1, offset=0)
    else:
        state["offset"] += len(items)
    if state["complete"]:
        return
    times = sorted((row["finished_at"] for row in state["rows"].values()), reverse=True)
    if len(times) >= 30 and items:
        boundary = min(times[29], state["start"] - WINDOW_SECONDS)
        if all(type(item.get("started_at")) is int and item["started_at"] < boundary for item in items):
            state["complete"] = True
