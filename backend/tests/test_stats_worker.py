import asyncio

from test_stats_lineup import setup_match

from app.statistics.models import PlayerStats
from app.statistics.work import claim
from app.statistics.worker import process


class Failure:
    async def advance(self, player_id, state):
        raise TimeoutError


def test_retry_and_exhaustion():
    sessions = setup_match()
    with sessions.begin() as session:
        session.query(PlayerStats).filter(PlayerStats.faceit_player_id != "0").update({"next_due_at_ms": 999999})
    for now in (100, 5100, 35100):
        job = claim(sessions, now)
        asyncio.run(process(sessions, job, Failure(), lambda: now))
    with sessions() as session:
        row = session.get(PlayerStats, ("m", "0"))
        assert row.work_state == "dead_letter"
        assert row.outcome
