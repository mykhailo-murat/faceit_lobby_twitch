"""Disposable loopback EBS for the rendered extension acceptance test."""

import asyncio
import base64
import json
import socket
import sys
import time
from pathlib import Path
from threading import Thread

import httpx
import jwt
import uvicorn
from alembic import command
from alembic.config import Config
from sqlalchemy import URL

from app.channels.settings import ChannelSettings
from app.main import create_app

SECRET = b"ui-acceptance-twitch-fixture-key!"
PROOF_SECRET = b"ui-acceptance-preview-fixture-key"


def authorization(channel, role="broadcaster", valid_seconds=300):
    return {
        "channelId": channel,
        "role": role,
        "token": jwt.encode({
            "channel_id": channel, "role": role, "exp": int(time.time()) + valid_seconds,
        }, SECRET, algorithm="HS256"),
    }


def provider(request):
    name = request.url.params.get("nickname") or request.url.path.rsplit("/", 1)[-1]
    if name == "Missing":
        return httpx.Response(404)
    return httpx.Response(200, json={
        "player_id": name,
        "nickname": name,
        "faceit_url": f"https://www.faceit.com/en/players/{name}",
        "games": {} if name == "Ineligible" else {"cs2": {"game_player_id": "test-steam"}},
    })


def main():
    path = Path(sys.argv[1]) / "ui-fixture.sqlite3"
    database = URL.create("sqlite", database=str(path))
    config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    config.attributes["database_url"] = database
    command.upgrade(config, "head")
    settings = ChannelSettings(base64.b64encode(SECRET).decode(), PROOF_SECRET, "fixture-key")
    delay_started = asyncio.Event()
    delay_release = asyncio.Event()

    async def controlled_provider(request):
        if not request.url.params and request.url.path.endswith("/Delayed"):
            delay_started.set()
            await delay_release.wait()
        return provider(request)

    app = create_app(database, channel_settings=settings, provider_transport=httpx.MockTransport(controlled_provider))

    @app.get("/fixture/delayed")
    async def delayed_status():
        return {"started": delay_started.is_set()}

    @app.post("/fixture/release-delayed")
    async def release_delayed():
        delay_release.set()
        return {"released": True}
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen(128)
        server = uvicorn.Server(uvicorn.Config(app, log_level="warning", access_log=False))
        print(json.dumps({
            "origin": f"http://127.0.0.1:{listener.getsockname()[1]}",
            "owner": authorization("fixture-a"),
            "other": authorization("fixture-b"),
            "viewer": authorization("fixture-a", "viewer"),
        }), flush=True)

        def wait_for_parent():
            sys.stdin.readline()
            server.should_exit = True

        Thread(target=wait_for_parent, daemon=True).start()
        server.run(sockets=[listener])


if __name__ == "__main__":
    main()
