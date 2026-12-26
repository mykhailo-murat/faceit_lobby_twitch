"""Disposable loopback EBS for real desktop/mobile roster acceptance."""

import base64
import json
import socket
import sys
import time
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
from app.matches.intake_repository import MatchWriteFailed
from app.matches.settings import MatchSettings

WEBHOOK_TOKEN = "fixture-roster-webhook-secret-not-real"


def main():
    path = Path(sys.argv[1]) / "roster-ui-fixture.sqlite3"
    url = URL.create("sqlite", database=str(path))
    config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    config.attributes["database_url"] = url
    command.upgrade(config, "head")
    now = 1000
    realtime_started = None
    responses = {}
    calls = 0
    last_provider_wall_ms = 0
    completion_blocked = False
    completion_failures = 0
    original_complete = None

    def clock():
        return now if realtime_started is None else now + int((time.monotonic() - realtime_started) * 1000)

    async def match_provider(request):
        nonlocal calls, last_provider_wall_ms
        if "/matches/" not in request.url.path:
            return provider(request)
        calls += 1
        identity = request.url.path.rsplit("/", 1)[-1]
        outcome = responses.get(identity, 503)
        last_provider_wall_ms = time.time_ns() // 1_000_000
        return httpx.Response(outcome) if isinstance(outcome, int) else httpx.Response(200, json=outcome)

    app = create_app(
        url, channel_settings=ChannelSettings(base64.b64encode(SECRET).decode(), PROOF_SECRET, "fixture-key"),
        match_settings=MatchSettings(webhook_token=WEBHOOK_TOKEN),
        provider_transport=httpx.MockTransport(match_provider), match_clock=clock, admission_clock=clock,
    )

    def complete(claim, outcome, observed_at):
        nonlocal completion_failures
        if completion_blocked:
            completion_failures += 1
            raise MatchWriteFailed()
        return original_complete(claim, outcome, observed_at)

    @app.post("/fixture/control")
    async def control(data: dict):
        nonlocal now, realtime_started, completion_blocked, original_complete
        if "block_completion" in data:
            if original_complete is None:
                original_complete = app.state.match_scheduler.verification.complete
                app.state.match_scheduler.verification.complete = complete
            completion_blocked = data["block_completion"]
        now = data["now"]
        realtime_started = time.monotonic() if data.get("realtime") else None
        match_id = data["match_id"]
        status = data["status"]
        if status == "UNAVAILABLE":
            responses[match_id] = 503
        else:
            payload = details(match_id=match_id, status=status, started_at=data["started_at"])
            for team in payload["teams"].values():
                for player in team["roster"]:
                    player["player_id"] = data.get("prefix", "") + player["player_id"]
                    player["nickname"] = data.get("label", "") + player["nickname"]
            if data.get("invalid") == "nickname":
                del payload["teams"]["faction1"]["roster"][0]["nickname"]
            elif data.get("invalid") == "membership":
                payload["teams"]["faction1"]["roster"][0]["player_id"] = "replacement"
            responses[match_id] = payload
        app.state.match_scheduler.wake()
        return {"changed": True}

    @app.get("/fixture/metrics")
    async def metrics():
        return {"calls": calls, "completed": app.state.match_scheduler.completed,
                "completion_failures": completion_failures,
                "now": clock(), "wall_ms": time.time_ns() // 1_000_000,
                "last_provider_wall_ms": last_provider_wall_ms}

    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen(128)
        server = uvicorn.Server(uvicorn.Config(app, log_level="warning", access_log=False))
        print(json.dumps({
            "origin": f"http://127.0.0.1:{listener.getsockname()[1]}",
            "owner": authorization("fixture-a", valid_seconds=1200),
            "other": authorization("fixture-b", valid_seconds=1200),
            "viewer": authorization("fixture-a", "viewer", 1200),
            "otherViewer": authorization("fixture-b", "viewer", 1200),
            "nonparticipant": authorization("fixture-c", valid_seconds=1200),
            "nonparticipantViewer": authorization("fixture-c", "viewer", 1200),
            "webhookToken": WEBHOOK_TOKEN,
        }), flush=True)

        def wait_for_parent():
            sys.stdin.readline()
            server.should_exit = True

        Thread(target=wait_for_parent, daemon=True).start()
        server.run(sockets=[listener])


if __name__ == "__main__":
    main()
