from copy import deepcopy

from app.integrations.faceit.client import ProviderError
from app.statistics.history import new_progress
from app.statistics.maps import breakdown
from app.statistics.recent import summarize
from app.statistics.work import settle


def resume(job, now):
    state = job.progress
    if not state:
        return new_progress(job.start or now // 1000)
    if job.start is not None and state["start"] != job.start:
        fresh = new_progress(job.start)
        fresh["profile"] = state["profile"]
        fresh["lifetime"] = state["lifetime"]
        if state["stage"] in ("history", "stats", "done"):
            fresh["stage"] = "history"
            fresh["rows"] = {key: row for key, row in state["rows"].items()
                             if row["finished_at"] <= job.start and "map_id" in row}
        else:
            fresh["stage"] = state["stage"]
        return fresh
    return deepcopy(state)


def result(job, state):
    rows = list(state["rows"].values())
    recent, metrics = summarize(rows, state["complete"])
    return {"recent": recent, "metrics": metrics, "lifetime": state["lifetime"],
            "maps": breakdown(rows, job.start or state["start"], job.pool, state["complete"])}


async def process(sessions, job, provider, clock):
    state = resume(job, clock())
    failed = False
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
        failed = True
    except (ValueError, TypeError, KeyError, AttributeError, OverflowError):
        failed = True
    if job.start is None:
        # Candidates retain reusable evidence but cannot become a published snapshot.
        if failed or state["stage"] == "done":
            state["stage"] = "history"
            settle(sessions, job, clock(), progress=state, retry=2**62)
        else:
            settle(sessions, job, clock(), progress=state)
    elif failed or state["stage"] == "done":
        settle(sessions, job, clock(), outcome=result(job, state), progress=state, failed=failed)
    else:
        settle(sessions, job, clock(), progress=state)
    return delay
