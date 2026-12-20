import asyncio
import math
import os
import time
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import httpx
import pytest
from fastapi.testclient import TestClient
from test_channel_acceptance import (
    SETTINGS,
    database,
    endpoint,
    headers,
    preview,
    provider_profile,
)

from app.integrations.faceit.client import FaceitClient, ProviderError
from app.main import create_app


def test_ten_concurrent_channels_measure_operation_latency(tmp_path):
    url = database(tmp_path)
    provider_duration = {}
    active = 0
    peak = 0
    measurements = {name: [] for name in ("read", "save", "replace", "unlink")}
    cycle_seconds = float(os.getenv("CHANNEL_LOAD_CYCLE_SECONDS", "0"))

    async def provider(request):
        nonlocal active, peak
        player = request.url.params.get("nickname") or request.url.path.rsplit("/", 1)[-1]
        start = time.perf_counter()
        active += 1
        peak = max(peak, active)
        try:
            await asyncio.sleep(0.02)
            return httpx.Response(200, json=provider_profile(player))
        finally:
            active -= 1
            provider_duration[player] = time.perf_counter() - start

    def wave(channels, operation):
        barrier = Barrier(len(channels))

        def request(index):
            barrier.wait(timeout=5)
            return operation(index)

        with ThreadPoolExecutor(max_workers=len(channels)) as workers:
            return list(workers.map(request, range(len(channels))))

    app = create_app(url, channel_settings=SETTINGS, provider_transport=httpx.MockTransport(provider))
    start = time.monotonic()
    with TestClient(app) as client:
        for cycle in range(5):
            if cycle_seconds:
                time.sleep(max(0, start + cycle * cycle_seconds - time.monotonic()))
            # Quick PR runs use fresh channel identities to preserve the real quota.
            channels = [f"channel-{index}" if cycle_seconds else f"channel-{cycle}-{index}"
                        for index in range(10)]

            def timed(operation, index, *, selection=None, old=None):
                channel = channels[index]
                path = endpoint(channel)
                auth = headers(channel)
                began = time.perf_counter()
                if operation == "read":
                    response = client.get(path, headers=auth)
                elif operation == "unlink":
                    response = client.delete(path, headers=auth, params={"expected_player_id": old})
                else:
                    response = client.put(path, headers=auth, json={
                        "faceit_player_id": selection["profile"]["faceit_player_id"],
                        "preview_proof": selection["preview_proof"],
                    })
                elapsed = time.perf_counter() - began
                assert response.status_code == 200, response.json()
                if selection:
                    elapsed -= provider_duration[selection["profile"]["faceit_player_id"]]
                return elapsed, response.json()["link"]

            reads = wave(channels, lambda i: timed("read", i))
            assert all(link is None for _, link in reads)
            first = wave(channels, lambda i: preview(client, channels[i], f"first-{cycle}-{i}"))
            saved = wave(channels, lambda i: timed("save", i, selection=first[i]))
            assert all(link["faceit_player_id"] == f"first-{cycle}-{i}" for i, (_, link) in enumerate(saved))
            second = wave(channels, lambda i: preview(client, channels[i], f"second-{cycle}-{i}"))
            replaced = wave(channels, lambda i: timed("replace", i, selection=second[i]))
            assert all(link["faceit_player_id"] == f"second-{cycle}-{i}" for i, (_, link) in enumerate(replaced))
            removed = wave(channels, lambda i: timed("unlink", i, old=f"second-{cycle}-{i}"))
            assert all(link is None for _, link in removed)
            for label, values in zip(measurements, (reads, saved, replaced, removed), strict=True):
                measurements[label].extend(duration * 1000 for duration, _ in values)
        if cycle_seconds:
            time.sleep(max(0, start + 5 * cycle_seconds - time.monotonic()))

    assert peak >= 10
    for name, values in measurements.items():
        assert len(values) == 50
        p95 = sorted(values)[math.ceil(len(values) * 0.95) - 1]
        print(f"{name} p95={p95:.1f} ms (n={len(values)})")
        assert p95 <= 500
    print(f"peak concurrent provider verifications={peak}")


def test_verification_deadline_and_unavailable_provider():
    deadline = 0.1

    async def exercise():
        async def delayed(_):
            await asyncio.sleep(1)
            return httpx.Response(200, json=provider_profile("p"))

        async with httpx.AsyncClient(transport=httpx.MockTransport(delayed)) as http:
            client = FaceitClient(http, "fixture-key", deadline=deadline)
            for verification in (client.lookup, client.revalidate):
                start = time.perf_counter()
                try:
                    await verification("p")
                    raise AssertionError("Expected deadline")
                except ProviderError as error:
                    assert str(error) == "provider_timeout"
                    elapsed = time.perf_counter() - start
                    print(f"controlled verification deadline: {elapsed:.3f}s")
                    assert elapsed <= 0.2

        def unavailable(request):
            raise httpx.ConnectError("fixture unavailable", request=request)

        async with httpx.AsyncClient(transport=httpx.MockTransport(unavailable)) as http:
            client = FaceitClient(http, "fixture-key")
            try:
                await client.lookup("p")
                raise AssertionError("Expected unavailable provider")
            except ProviderError as error:
                assert str(error) == "provider_unavailable"

    asyncio.run(exercise())


@pytest.mark.skipif(os.getenv("CHANNEL_FULL_DEADLINE") != "1", reason="Full-duration verification deadline")
def test_default_provider_deadline_at_ten_channels():
    async def delayed(request):
        player = request.url.params.get("nickname") or request.url.path.rsplit("/", 1)[-1]
        await asyncio.sleep(9.7 if player.startswith("near") else 12)
        return httpx.Response(200, json=provider_profile(player))

    async def exercise():
        async with httpx.AsyncClient(transport=httpx.MockTransport(delayed)) as http:
            client = FaceitClient(http, "fixture-key")

            async def check(index):
                verify = client.lookup if index % 2 else client.revalidate
                player = f"near-{index}" if index < 5 else f"slow-{index}"
                start = time.perf_counter()
                if index < 5:
                    assert (await verify(player)).player_id == player
                else:
                    with pytest.raises(ProviderError, match="provider_timeout"):
                        await verify(player)
                return time.perf_counter() - start

            durations = await asyncio.gather(*(check(index) for index in range(10)))
            print(f"default verification max={max(durations):.3f}s across ten requests")
            assert max(durations) <= 10

    asyncio.run(exercise())
