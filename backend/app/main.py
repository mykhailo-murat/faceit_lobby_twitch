from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import URL, create_engine
from sqlalchemy.orm import sessionmaker

from app.channels import router as channels_router
from app.db import get_database_url
from app.matches import router as matches_router


def create_app(database_url: str | URL | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        engine = create_engine(database_url if database_url is not None else get_database_url())
        app.state.session_factory = sessionmaker(engine)
        try:
            yield
        finally:
            engine.dispose()

    app = FastAPI(title="FACEIT Lobby for Twitch", lifespan=lifespan)
    app.include_router(channels_router)
    app.include_router(matches_router)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app
