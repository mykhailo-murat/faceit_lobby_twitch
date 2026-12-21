from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import URL, create_engine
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


def create_app(database_url: str | URL | None = None, *,
               channel_settings: ChannelSettings | None = None,
               provider_transport: httpx.AsyncBaseTransport | None = None) -> FastAPI:
    settings = channel_settings if channel_settings is not None else ChannelSettings.from_env()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        engine = create_engine(database_url if database_url is not None else get_database_url())
        enable_sqlite_foreign_keys(engine)
        configure_sqlite_journal(engine)
        app.state.session_factory = sessionmaker(engine)
        app.state.channel_authorization = None
        app.state.channel_service = None
        app.state.faceit_http = None
        try:
            try:
                authorization = TwitchAuthorization(settings.twitch_secret)
                proofs = PreviewProofs(settings.preview_secret)
                if authorization.key == settings.preview_secret or not settings.faceit_key.strip():
                    raise ValueError("Invalid channel configuration credentials")
            except ValueError:
                yield
            else:
                async with httpx.AsyncClient(transport=provider_transport) as http:
                    app.state.faceit_http = http
                    app.state.channel_authorization = authorization
                    app.state.channel_service = ChannelLinkService(
                        FaceitClient(http, settings.faceit_key), proofs, VerificationQuota(),
                        ChannelLinkRepository(app.state.session_factory),
                    )
                    yield
        finally:
            app.state.channel_authorization = None
            app.state.channel_service = None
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
    publish_channel_contract(app)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app
