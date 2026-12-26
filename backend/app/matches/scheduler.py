"""One lifespan-managed verifier for durable, known match IDs."""

import asyncio
import logging
import time
from collections.abc import Callable
from typing import Protocol

from sqlalchemy.orm import Session, sessionmaker

from app.integrations.faceit.client import FaceitClient
from app.integrations.faceit.history import FaceitHistory
from app.integrations.faceit.match_details import MatchDetails
from app.integrations.faceit.notifications import Notification
from app.matches.intake_repository import (
    IntakeRepository,
    MatchCommitUnknown,
    MatchWriteFailed,
)
from app.matches.verification_policy import ProviderAdmission
from app.matches.verification_repository import (
    PendingVerification,
    VerificationRepository,
)
from app.matches.work_repository import WorkRepository
from app.statistics.work import claim as claim_stats
from app.statistics.worker import process

logger = logging.getLogger(__name__)


class MatchProvider(Protocol):
    async def verify_match(self, match_id: str) -> MatchDetails: ...


def utc_clock_ms() -> int:
    return time.time_ns() // 1_000_000


def monotonic_clock_ms() -> int:
    return time.monotonic_ns() // 1_000_000


async def database_call[T](operation: Callable[..., T], *args) -> T:
    """Wait for a short DB operation to finish even if shutdown cancels its caller."""
    task = asyncio.create_task(asyncio.to_thread(operation, *args))
    try:
        return await asyncio.shield(task)
    except asyncio.CancelledError:
        try:
            await task
        except (MatchWriteFailed, MatchCommitUnknown):
            logger.warning("match database operation did not complete during shutdown")
        raise


class MatchScheduler:
    def __init__(self, sessions: sessionmaker[Session], provider: MatchProvider | None, *,
                 utc_ms: Callable[[], int] = utc_clock_ms,
                 monotonic_ms: Callable[[], int] = monotonic_clock_ms,
                 admission: ProviderAdmission | None = None) -> None:
        self.work = WorkRepository(sessions)
        self.verification = VerificationRepository(sessions)
        self.provider = provider
        self.sessions = sessions
        self.statistics = (FaceitHistory(provider) if isinstance(provider, FaceitClient)
                           and sessions.kw.get("info", {}).get("statistics") else None)
        self.utc_ms = utc_ms
        self.monotonic_ms = monotonic_ms
        self.admission = admission if admission is not None else ProviderAdmission()
        self._wake = asyncio.Event()
        self._observation_lock = asyncio.Lock()
        self._pending: PendingVerification | None = None
        self._recover_needed = False
        self.provider_starts = 0
        self.completed = 0
        self.storage_failures = 0
        self.last_due_lag_ms = 0

    @property
    def pending_result(self) -> PendingVerification | None:
        """Observed result awaiting durable completion, including during retries."""
        return self._pending

    def wake(self) -> None:
        self._wake.set()

    async def accept_terminal(self, intake: IntakeRepository, event: Notification, now_ms: int) -> str:
        # Order terminal intake against registration of a newly observed provider result.
        # The repository rechecks the captured claim inside its durable transaction.
        async with self._observation_lock:
            return await database_call(intake.accept, event, now_ms, self._pending)

    async def recover(self) -> None:
        now = self.utc_ms()
        observations = await database_call(self.verification.pending_observations)
        for observation in observations:
            await database_call(self.verification.complete, *observation, now)
        await database_call(self.work.recover_startup, now)
        self._recover_needed = False

    async def _publish_pending(self, pending: PendingVerification) -> None:
        if await database_call(self.verification.record_observation, *pending):
            await database_call(self.verification.complete, *pending)
        self._pending = None
        self.completed += 1

    async def run_once(self) -> bool:
        if self._pending is not None:
            await self._publish_pending(self._pending)
            return True
        if self._recover_needed:
            await self.recover()
        if not self.admission.ready(self.monotonic_ms()):
            return False
        try:
            claim = await database_call(self.work.claim_due, self.utc_ms())
        except (MatchWriteFailed, MatchCommitUnknown):
            self._recover_needed = True
            raise
        if claim is None:
            if self.statistics is None or not self.admission.ready_for_statistics(self.monotonic_ms()):
                return False
            job = await database_call(claim_stats, self.sessions, self.utc_ms())
            if not job or not self.admission.try_start(self.monotonic_ms()):
                return False
            retry = None
            try:
                retry = await process(self.sessions, job, self.statistics, self.utc_ms)
            finally:
                self.admission.finish(self.monotonic_ms(), retry)
            return True
        self.last_due_lag_ms = max(0, self.utc_ms() - claim.due_at_ms)
        try:
            expired = await database_call(self.verification.expire_if_window_elapsed, claim, self.utc_ms())
        except (MatchWriteFailed, MatchCommitUnknown):
            self._recover_needed = True
            raise
        if expired:
            return True
        if self.provider is None:
            result = MatchDetails("unsuccessful", reason="provider_unconfigured")
        elif self.admission.try_start(self.monotonic_ms()):
            self.provider_starts += 1
            result = None
            try:
                result = await self.provider.verify_match(claim.match_id)
            finally:
                self.admission.finish(self.monotonic_ms(), result.retry_after if result else None)
        else:
            await database_call(self.work.release_claim, claim, self.utc_ms())
            return False
        observed_at = self.utc_ms()
        async with self._observation_lock:
            self._pending = (claim, result, observed_at)
        await self._publish_pending(self._pending)
        return True

    async def run(self) -> None:
        while True:
            self._wake.clear()
            try:
                processed = await self.run_once()
                if processed:
                    await asyncio.sleep(0)
                    continue
            except (MatchWriteFailed, MatchCommitUnknown):
                self.storage_failures += 1
                logger.warning("match scheduler storage operation unavailable")
            try:
                await asyncio.wait_for(self._wake.wait(), timeout=0.25)
            except TimeoutError:
                pass
