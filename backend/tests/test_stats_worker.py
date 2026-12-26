import asyncio
import json

import httpx
import pytest
from test_stats_lineup import setup_match

from app.integrations.faceit.client import FaceitClient
from app.integrations.faceit.history import FaceitHistory
from app.statistics.history import new_progress
from app.statistics.models import PlayerStats
from app.statistics.schemas import Card
from app.statistics.work import claim
from app.statistics.worker import process, resume


class Failure:
    async def advance(self, player_id, state):
        raise TimeoutError


def test_retry_and_exhaustion():
    sessions = setup_match()
    with sessions.begin() as session:
        session.query(PlayerStats).filter(PlayerStats.faceit_player_id != "0").update({"next_due_at_ms": 999999})
        state = new_progress(10)
        state.update(stage="history", confirmed=True)
        session.get(PlayerStats, ("m", "0")).progress = json.dumps(state)
    for now in (100, 5100, 35100):
        job = claim(sessions, now)
        asyncio.run(process(sessions, job, Failure(), lambda: now))
    with sessions() as session:
        row = session.get(PlayerStats, ("m", "0"))
        assert row.work_state == "dead_letter"
        assert row.outcome


@pytest.mark.parametrize("failure", ["profile", "cs2", "csgo", "first"])
def test_exhausted_request_preserves_independent_fields(failure):
    sessions = setup_match()
    with sessions.begin() as session:
        session.query(PlayerStats).filter(PlayerStats.faceit_player_id != "0").update({"next_due_at_ms": 999999})

    def handler(request):
        path = request.url.path
        step = path.split("/")[-2] if path.endswith("/stats") else path.split("/")[-1]
        if step == "0":
            step = "profile"
        if step == failure:
            return httpx.Response(503, headers={"Retry-After": "7"})
        if step == "profile":
            return httpx.Response(200, json={"player_id": "0", "avatar": "https://"})
        if step in ("cs2", "csgo"):
            return httpx.Response(200, json={"lifetime": {"Matches": "123"}})
        if step == "history":
            return httpx.Response(200, json={"items": [
                {"match_id": name, "finished_at": time, "game_id": "cs2", "status": "FINISHED"}
                for name, time in (("first", 9), ("second", 8))
            ]})
        return httpx.Response(200, json={"rounds": [{"round_stats": {"Map": "de_dust2"},
            "teams": [{"players": [{"player_id": "0", "player_stats": {"Kills": "12", "Result": "1"}}]}]}]})

    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            provider = FaceitHistory(FaceitClient(client, "fixture"))
            for now in range(100, 100000, 1000):
                job = claim(sessions, now)
                if job:
                    await process(sessions, job, provider, lambda: now)

    asyncio.run(run())
    with sessions() as session:
        row = session.get(PlayerStats, ("m", "0"))
        assert row.work_state == "dead_letter"
        data = json.loads(row.outcome)
        assert data["metrics"]["kills"] == {"value": 12, "count": 1 if failure == "first" else 2}
        assert data["lifetime"]["cs2"] == (None if failure == "cs2" else 123)
        assert data["lifetime"]["csgo"] == (None if failure == "csgo" else 123)
        assert row.avatar_url is None
        Card.model_validate(dict(data, nickname=row.nickname, faceit_player_id="0", avatar_url=row.avatar_url,
                                 country=row.country, elo=row.elo, skill_level=row.skill_level))


def test_malformed_avatar_does_not_break_team_validation():
    async def run():
        def handler(request):
            return httpx.Response(200, json={"player_id": "0", "avatar": "https://", "country": "ua"})

        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            await FaceitHistory(FaceitClient(client, "fixture")).advance("0", state)

    state = new_progress(10)
    asyncio.run(run())
    assert state["profile"]["avatar_url"] is None
    assert state["profile"]["country"] == "ua"


def test_confirmation_restarts_candidate_even_at_identical_cutoff():
    sessions = setup_match()
    state = new_progress(10)
    state.update(stage="history", complete=True, offset=100, pages=2, ranges=[[0, 4]],
                 rows={"old": {"match_id": "old", "finished_at": 8, "map_id": "de_dust2"}})
    with sessions.begin() as session:
        session.get(PlayerStats, ("m", "0")).progress = json.dumps(state)
    job = claim(sessions, 100)
    fresh = resume(job, 100)
    assert not fresh["complete"]
    assert fresh["offset"] == fresh["pages"] == 0
    assert fresh["ranges"] == []
    assert fresh["rows"] == {}
    assert fresh["cached"] == state["rows"]
