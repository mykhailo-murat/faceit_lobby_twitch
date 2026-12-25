import asyncio
from importlib.util import find_spec
from threading import Event

import httpx
import pytest
from test_match_intake_repository import notification, repository
from test_match_intake_repository import sessions as intake_sessions
from test_match_verification_repository import eligible

from app.matches.models import Match, MatchVerificationWork, PlayerMatchSelection

sessions = intake_sessions


def test_scheduler_drives_durable_known_work_and_leaves_backpressure_due(sessions):
    assert find_spec("app.matches.scheduler") is not None, "Lifespan scheduler missing"
    from app.matches.scheduler import MatchScheduler
    from app.matches.verification_policy import ProviderAdmission

    class Provider:
        async def verify_match(self, match_id):
            assert match_id == "m"
            return eligible(match_id, 42)

    async def exercise():
        repository(sessions).accept(notification(), 100)
        now = 100
        admission = ProviderAdmission(maximum=1)
        scheduler = MatchScheduler(sessions, Provider(), utc_ms=lambda: now,
                                   monotonic_ms=lambda: now, admission=admission)
        assert await scheduler.run_once()
        now = 15100
        assert not await scheduler.run_once()
        with sessions() as session:
            assert session.get(Match, "m").roster_valid == 1
            assert session.get(MatchVerificationWork, "m").claimed_generation is None
        now = 60100
        assert await scheduler.run_once()

    asyncio.run(exercise())


def test_cancelled_provider_leaves_recoverable_claim(sessions):
    assert find_spec("app.matches.scheduler") is not None
    from app.matches.scheduler import MatchScheduler
    from app.matches.work_repository import WorkRepository

    async def exercise():
        started = asyncio.Event()

        class Provider:
            async def verify_match(self, _):
                started.set()
                await asyncio.Event().wait()

        repository(sessions).accept(notification(), 100)
        scheduler = MatchScheduler(sessions, Provider(), utc_ms=lambda: 100)
        task = asyncio.create_task(scheduler.run_once())
        await asyncio.wait_for(started.wait(), 2)
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
        with sessions() as session:
            assert session.get(MatchVerificationWork, "m").claimed_generation is not None
        work = WorkRepository(sessions)
        work.recover_startup(200)
        assert work.claim_due(200) is not None

    asyncio.run(exercise())


def test_terminal_intake_orders_provider_result_registration(sessions, monkeypatch):
    from app.matches.scheduler import MatchScheduler

    async def exercise():
        provider_started = asyncio.Event()
        provider_release = asyncio.Event()
        provider_returned = asyncio.Event()
        terminal_started = Event()
        terminal_release = Event()

        class Provider:
            async def verify_match(self, _):
                provider_started.set()
                await provider_release.wait()
                provider_returned.set()
                return eligible("m", 42)

        intake = repository(sessions)
        intake.accept(notification(), 100)
        original_accept = intake.accept

        def delayed_accept(*args):
            terminal_started.set()
            assert terminal_release.wait(4)
            return original_accept(*args)

        monkeypatch.setattr(intake, "accept", delayed_accept)
        scheduler = MatchScheduler(sessions, Provider(), utc_ms=lambda: 100)
        verification = asyncio.create_task(scheduler.run_once())
        await asyncio.wait_for(provider_started.wait(), 2)
        terminal = asyncio.create_task(scheduler.accept_terminal(
            intake, notification("match_status_finished"), 101,
        ))
        try:
            assert await asyncio.to_thread(terminal_started.wait, 2)
            provider_release.set()
            await asyncio.wait_for(provider_returned.wait(), 2)
            assert scheduler.pending_result is None
        finally:
            terminal_release.set()

        assert await terminal == "accepted"
        assert await verification
        assert scheduler.pending_result is None
        with sessions() as session:
            match = session.get(Match, "m")
            assert (match.lifecycle_state, match.roster_valid) == ("finished", 0)
            assert session.get(PlayerMatchSelection, "p1-0") is None

    asyncio.run(exercise())


@pytest.mark.parametrize(("status", "body"), [(503, b""), (200, b"invalid"), (200, b"{}")])
def test_provider_retry_after_keeps_due_work_without_starting_early(sessions, status, body):
    from app.integrations.faceit.client import FaceitClient
    from app.matches.scheduler import MatchScheduler

    async def exercise():
        repository(sessions).accept(notification(), 100)
        now = 100
        calls = []

        def unavailable(request):
            calls.append(request)
            return httpx.Response(status, content=body, headers={"Retry-After": "60"})

        async with httpx.AsyncClient(transport=httpx.MockTransport(unavailable)) as http:
            scheduler = MatchScheduler(sessions, FaceitClient(http, "fixture-key"),
                                       utc_ms=lambda: now, monotonic_ms=lambda: now)
            assert await scheduler.run_once()
            now = 5100
            assert not await scheduler.run_once()
            now = 60099
            assert not await scheduler.run_once()
            with sessions() as session:
                row = session.get(MatchVerificationWork, "m")
                assert row.next_due_at_ms == 5100 and row.claimed_generation is None
            now = 60100
            assert await scheduler.run_once()
            assert len(calls) == 2

    asyncio.run(exercise())
