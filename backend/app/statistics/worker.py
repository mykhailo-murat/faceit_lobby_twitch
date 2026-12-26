from copy import deepcopy

from app.integrations.faceit.client import ProviderError
from app.statistics.history import new_progress
from app.statistics.maps import breakdown
from app.statistics.recent import summarize
from app.statistics.work import settle


def resume(job, now):
    state = job.progress
    if not state:
        state = new_progress(job.start or now // 1000)
        state["confirmed"] = job.start is not None
        return state
    if job.start is None or (state.get("confirmed") and state["start"] == job.start):
        return deepcopy(state)

    # Recheck coverage from the first page even when the candidate cutoff matches.
    fresh = new_progress(job.start)
    fresh.update(confirmed=True, profile=state["profile"], lifetime=state["lifetime"])
    if state["stage"] in ("history", "stats", "done"):
        fresh["stage"] = "history"
        fresh["cached"] = {key: row for key, row in state["rows"].items()
                           if row["finished_at"] <= job.start and "map_id" in row}
    else:
        fresh["stage"] = state["stage"]
    return fresh


def skip_failed_step(state):
    state["failed"] = True
    stage = state["stage"]
    if stage == "stats":
        state["pending"].pop(0)
        if not state["pending"]:
            state["stage"] = "done"
    else:
        state["stage"] = {"profile": "cs2", "cs2": "csgo", "csgo": "history", "history": "done"}[stage]


def result(job, state):
    rows = list(state["rows"].values())
    recent, metrics = summarize(rows, state["complete"])
    return {"recent": recent, "metrics": metrics, "lifetime": state["lifetime"],
            "maps": breakdown(rows, job.start or state["start"], job.pool, state["complete"])}


async def process(sessions, job, provider, clock):
    state = resume(job, clock())
    delay = None
    try:
        if job.attempts > 3:
            raise ValueError("Expired retry budget")
        await provider.advance(job.player_id, state)
    except (ProviderError, TimeoutError) as exc:
        delay = getattr(exc, "retry_after", None)
        if job.attempts < 3:
            now = clock()
            retry = now + max((5, 30)[job.attempts - 1], delay or 0) * 1000
            settle(sessions, job, now, progress=resume(job, now), retry=retry)
            return delay
        skip_failed_step(state)
    except (ValueError, TypeError, KeyError, AttributeError, OverflowError):
        skip_failed_step(state)
    if state["stage"] != "done":
        settle(sessions, job, clock(), progress=state)
    elif job.start is None:
        # Park completed candidates until confirmation resets their coverage.
        settle(sessions, job, clock(), progress=state, retry=2**62)
    else:
        settle(sessions, job, clock(), outcome=result(job, state), progress=state, failed=state.get("failed", False))
    return delay
