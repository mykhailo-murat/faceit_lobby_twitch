import math
import os
import statistics
import time
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from fastapi.testclient import TestClient
from test_match_acceptance import MatchFixture
from test_match_details import details


def test_ten_paced_roster_sessions_have_no_provider_amplification(tmp_path):
    fixture = MatchFixture(tmp_path)
    fixture.responses["m"] = details(match_id="m", started_at=42)
    cadence = float(os.getenv("MATCH_LOAD_CYCLE_SECONDS", "0"))
    waves = int(os.getenv("MATCH_LOAD_WAVES", "5"))
    durations = []
    with TestClient(fixture.app()) as client:
        fixture.link(client, "a", "p1-0")
        fixture.link(client, "b", "p2-0")
        fixture.notify(client)
        fixture.wait_roster(client, lambda state: state["state"] == "available")
        baseline = len(fixture.calls)
        started = time.monotonic()
        with ThreadPoolExecutor(max_workers=10) as workers:
            for wave in range(waves):
                if cadence:
                    time.sleep(max(0, started + cadence * wave - time.monotonic()))
                barrier = Barrier(10)

                def read(index):
                    channel, player = ("a", "p1-0") if index < 6 else ("b", "p2-0")
                    barrier.wait(timeout=5)
                    start = time.perf_counter()
                    state = fixture.roster(client, channel)
                    duration = (time.perf_counter() - start) * 1000
                    assert state["state"] == "available"
                    assert state["roster"]["linked_faceit_player_id"] == player
                    assert [len(team["players"]) for team in state["roster"]["teams"]] == [5, 5]
                    return duration

                durations.extend(workers.map(read, range(10)))
        elapsed = time.monotonic() - started
        assert len(fixture.calls) == baseline
    p95 = sorted(durations)[math.ceil(len(durations) * 0.95) - 1]
    print(f"roster reads n={len(durations)} p50={statistics.median(durations):.1f}ms "
          f"p95={p95:.1f}ms max={max(durations):.1f}ms elapsed={elapsed:.1f}s "
          f"concurrency=10 channels=2 provider_amplification=0")
    assert p95 <= 500



def test_six_real_provider_deadlines():
    """Opt-in real-time NF-05 sample; short deterministic deadline tests run in the normal gate."""
    import asyncio

    import httpx
    import pytest

    from app.integrations.faceit.client import FaceitClient

    if os.getenv("MATCH_FULL_PROVIDER_DEADLINE") != "1":
        pytest.skip("Set MATCH_FULL_PROVIDER_DEADLINE=1 for the real 72-second timing sample")

    async def exercise():
        active = peak = 0

        async def slow(_request):
            nonlocal active, peak
            active += 1
            peak = max(peak, active)
            try:
                await asyncio.sleep(15)
                return httpx.Response(200, json=details())
            finally:
                active -= 1

        elapsed = []
        async with httpx.AsyncClient(transport=httpx.MockTransport(slow)) as http:
            provider = FaceitClient(http, "fixture-key")
            started = time.monotonic()
            for index in range(6):
                await asyncio.sleep(max(0, started + index * 12 - time.monotonic()))
                attempt = time.monotonic()
                result = await provider.verify_match(f"known-{index}")
                elapsed.append(time.monotonic() - attempt)
                assert result.kind == "unsuccessful" and result.reason == "provider_timeout"
                assert active == 0
            await asyncio.sleep(max(0, started + 72 - time.monotonic()))
        print(f"provider deadline samples={len(elapsed)} max={max(elapsed):.3f}s "
              f"min={min(elapsed):.3f}s peak_in_flight={peak}")
        assert peak == 1 and max(elapsed) <= 10

    asyncio.run(exercise())
