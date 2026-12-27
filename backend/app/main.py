import asyncio
from collections import Counter
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager, suppress

import httpx
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import URL, create_engine, inspect
from sqlalchemy.orm import sessionmaker

from app.channels import router as channels_router
from app.channels.authorization import TwitchAuthorization
from app.channels.errors import register_channel_errors
from app.channels.rate_limit import VerificationQuota
from app.channels.repository import ChannelLinkRepository
from app.channels.routes import publish_channel_contract
from app.channels.selection import PreviewProofs
from app.channels.service import ChannelLinkService
from app.channels.settings import ChannelSettings
from app.db import (
    configure_sqlite_journal,
    enable_sqlite_foreign_keys,
    get_database_url,
)
from app.integrations.faceit.client import FaceitClient
from app.matches import router as matches_router
from app.matches.intake_repository import (
    IntakeRepository,
    MatchCommitUnknown,
    MatchWriteFailed,
)
from app.matches.rate_limit import RollingQuota
from app.matches.scheduler import MatchScheduler, utc_clock_ms
from app.matches.schemas import publish_match_contract
from app.matches.settings import MatchSettings
from app.matches.verification_policy import ProviderAdmission
from app.statistics.routes import publish_stats_contract
from app.statistics.routes import router as stats_router


def create_app(database_url: str | URL | None = None, *,
               channel_settings: ChannelSettings | None = None,
               provider_transport: httpx.AsyncBaseTransport | None = None,
               match_settings: MatchSettings | None = None,
               match_clock: Callable[[], int] = utc_clock_ms,
               admission_clock: Callable[[], int] | None = None) -> FastAPI:
    settings = channel_settings if channel_settings is not None else ChannelSettings.from_env()

    matches = match_settings if match_settings is not None else MatchSettings.from_env()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        engine = create_engine(database_url if database_url is not None else get_database_url())
        app.state.channel_authorization = None
        app.state.channel_service = None
        app.state.faceit_http = None
        app.state.roster_authorization = None
        app.state.match_provider = None
        app.state.match_scheduler = None
        app.state.match_intake = None
        app.state.match_store_available = False
        app.state.match_clock = match_clock
        app.state.match_settings = matches
        app.state.match_webhook_quota = RollingQuota(matches.webhook_events_per_minute)
        app.state.match_webhook_rejections = Counter()
        app.state.roster_quota = RollingQuota(matches.roster_reads_per_minute)
        try:
            enable_sqlite_foreign_keys(engine)
            configure_sqlite_journal(engine)
            app.state.stats_available = await asyncio.to_thread(
                lambda: inspect(engine).has_table("channel_stats_publications"))
            app.state.demo_available = app.state.stats_available and await asyncio.to_thread(
                lambda: inspect(engine).has_table("channel_demos"))
            app.state.stats_quota = RollingQuota(300)
            app.state.session_factory = sessionmaker(
                engine, info={"statistics": app.state.stats_available, "demo": app.state.demo_available})
            try:
                authorization = TwitchAuthorization(settings.twitch_secret)
            except ValueError:
                authorization = None
            app.state.roster_authorization = authorization
            app.state.match_webhook_token = matches.valid_webhook_token(
                settings, authorization.key if authorization else None,
            )
            async with httpx.AsyncClient(transport=provider_transport) as http:
                app.state.faceit_http = http
                provider = FaceitClient(http, settings.faceit_key) if settings.faceit_key.strip() else None
                app.state.match_provider = provider
                try:
                    proofs = PreviewProofs(settings.preview_secret)
                    if authorization is None or authorization.key == settings.preview_secret or provider is None:
                        raise ValueError("Invalid channel configuration credentials")
                except ValueError:
                    pass
                else:
                    app.state.channel_authorization = authorization
                    app.state.channel_service = ChannelLinkService(
                        provider, proofs, VerificationQuota(),
                        ChannelLinkRepository(app.state.session_factory),
                    )

                task = None
                # Legacy health/configuration environments may not yet have the match schema.
                if await asyncio.to_thread(lambda: inspect(engine).has_table("match_verification_work")):
                    app.state.match_intake = IntakeRepository(app.state.session_factory)
                    scheduler = MatchScheduler(
                        app.state.session_factory, provider, utc_ms=match_clock,
                        admission=ProviderAdmission(matches.provider_starts_per_minute),
                        **({"monotonic_ms": admission_clock} if admission_clock else {}),
                    )
                    try:
                        await scheduler.recover()
                    except (MatchWriteFailed, MatchCommitUnknown):
                        pass
                    else:
                        app.state.match_store_available = True
                        app.state.match_scheduler = scheduler
                        task = asyncio.create_task(scheduler.run())
                try:
                    yield
                finally:
                    if task is not None:
                        task.cancel()
                        with suppress(asyncio.CancelledError):
                            await task
        finally:
            app.state.channel_authorization = None
            app.state.channel_service = None
            app.state.roster_authorization = None
            app.state.match_scheduler = None
            app.state.match_intake = None
            app.state.match_store_available = False
            app.state.match_provider = None
            app.state.match_webhook_token = None
            engine.dispose()

    app = FastAPI(title="FACEIT Lobby for Twitch", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware, allow_origins=settings.cors_origins,
        allow_methods=["GET", "POST", "PUT", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
        expose_headers=["Retry-After", "WWW-Authenticate"],
    )
    register_channel_errors(app)
    app.include_router(channels_router)
    app.include_router(matches_router)
    app.include_router(stats_router)
    publish_channel_contract(app)
    publish_match_contract(app)
    publish_stats_contract(app)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app
