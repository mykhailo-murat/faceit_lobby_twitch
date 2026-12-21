"""Disposable loopback EBS for real desktop/mobile roster acceptance."""

import base64
import json
import socket
import sys
from pathlib import Path
from threading import Thread

import httpx
import uvicorn
from alembic import command
from alembic.config import Config
from channel_ui_fixture import PROOF_SECRET, SECRET, authorization, provider
from sqlalchemy import URL
from test_match_details import details

from app.channels.settings import ChannelSettings
from app.main import create_app
from app.matches.settings import MatchSettings

WEBHOOK_TOKEN = "fixture-roster-webhook-secret-not-real"


def main():
    path = Path(sys.argv[1]) / "roster-ui-fixture.sqlite3"
    url = URL.create("sqlite", database=str(path))
    config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    config.attributes["database_url"] = url
    command.upgrade(config, "head")
    now = 1000
    responses = {}
    calls = 0

    async def match_provider(request):
        nonlocal calls
        if "/matches/" not in request.url.path:
            return provider(request)
        calls += 1
        identity = request.url.path.rsplit("/", 1)[-1]
        outcome = responses.get(identity, 503)
        return httpx.Response(outcome) if isinstance(outcome, int) else httpx.Response(200, json=outcome)

    app = create_app(
        url, channel_settings=ChannelSettings(base64.b64encode(SECRET).decode(), PROOF_SECRET, "fixture-key"),
        match_settings=MatchSettings(webhook_token=WEBHOOK_TOKEN),
        provider_transport=httpx.MockTransport(match_provider), match_clock=lambda: now,
    )

    @app.post("/fixture/control")
    async def control(data: dict):
        nonlocal now
        now = data["now"]
        match_id = data["match_id"]
        status = data["status"]
        responses[match_id] = 503 if status == "UNAVAILABLE" else details(
            match_id=match_id, status=status, started_at=data["started_at"],
        )
        app.state.match_scheduler.wake()
        return {"changed": True}

    @app.get("/fixture/metrics")
    async def metrics():
        return {"calls": calls, "completed": app.state.match_scheduler.completed}

    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen(128)
        server = uvicorn.Server(uvicorn.Config(app, log_level="warning", access_log=False))
        print(json.dumps({
            "origin": f"http://127.0.0.1:{listener.getsockname()[1]}",
            "owner": authorization("fixture-a"), "other": authorization("fixture-b"),
            "viewer": authorization("fixture-a", "viewer"),
            "otherViewer": authorization("fixture-b", "viewer"),
            "webhookToken": WEBHOOK_TOKEN,
        }), flush=True)

        def wait_for_parent():
            sys.stdin.readline()
            server.should_exit = True

        Thread(target=wait_for_parent, daemon=True).start()
        server.run(sockets=[listener])


if __name__ == "__main__":
    main()
