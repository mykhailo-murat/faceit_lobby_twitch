from test_stats_lineup import setup_match

from app.statistics.models import Snapshot
from app.statistics.work import claim, settle


def test_atomic_publication_and_stale_claim():
    sessions = setup_match()
    for n in range(10):
        job = claim(sessions, 100)
        assert settle(sessions, job, 101, outcome={})
        assert not settle(sessions, job, 102, outcome={})
        with sessions() as session:
            assert (session.get(Snapshot, "m").published_at_ms is not None) == (n == 9)
