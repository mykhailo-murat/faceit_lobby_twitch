"""Lifecycle acceptance through the real EBS routes and migrated SQLite."""

import asyncio
import time
from threading import Event

import httpx
from fastapi.testclient import TestClient
from test_channel_acceptance import (
    SETTINGS,
    confirm,
    database,
    endpoint,
    headers,
    preview,
    provider_profile,
)
from test_match_details import details
from test_match_webhook_api import HEADERS, PATH, TOKEN, event

from app.main import create_app
from app.matches.settings import MatchSettings


class MatchFixture:
    def __init__(self, tmp_path):
        self.url = database(tmp_path)
        self.now = 1000
        self.responses = {}
        self.calls = []
        self.entered = Event()
        self.release = Event()
        self.delayed = None

    async def provider(self, request):
        identity = request.url.path.rsplit("/", 1)[-1]
        if "/matches/" not in request.url.path:
            return httpx.Response(200, json=provider_profile(request.url.params.get("nickname") or identity))
        self.calls.append(identity)
        if identity == self.delayed:
            self.entered.set()
            while not self.release.is_set():
                await asyncio.sleep(0.01)
        outcome = self.responses.get(identity, 503)
        return httpx.Response(outcome) if isinstance(outcome, int) else httpx.Response(200, json=outcome)

    def app(self):
        return create_app(self.url, channel_settings=SETTINGS,
                          match_settings=MatchSettings(webhook_token=TOKEN),
                          provider_transport=httpx.MockTransport(self.provider), match_clock=lambda: self.now)

    @staticmethod
    def link(client, channel, player):
        return confirm(client, channel, preview(client, channel, player))

    @staticmethod
    def roster(client, channel="a", role="viewer"):
        response = client.get(f"/api/v1/channels/{channel}/match-roster", headers=headers(channel, role))
        assert response.status_code == 200, response.text
        return response.json()

    @staticmethod
    def notify(client, name="match_object_created", match_id="m", **metadata):
        data = event(name, match_id)
        data["payload"]["teams"] = [{"roster": [{"id": "p1-0"}, {"id": "p2-0"}]}]
        data.update(metadata)
        result = client.post(PATH, headers=HEADERS, json=data)
        assert result.status_code == 204

    def wait_roster(self, client, predicate, channel="a"):
        deadline = time.monotonic() + 4
        while time.monotonic() < deadline:
            state = self.roster(client, channel)
            if predicate(state):
                return state
            time.sleep(0.025)
        raise AssertionError(f"Expected roster state did not arrive: {state}")


def test_lifecycle_grace_membership_and_cross_channel_link_changes(tmp_path):
    fixture = MatchFixture(tmp_path)
    fixture.responses["m"] = details(match_id="m", status="READY")
    with TestClient(fixture.app()) as client:
        for channel, player in (("a", "p1-0"), ("b", "p2-0"), ("c", "p1-0"), ("other", "unrelated")):
            fixture.link(client, channel, player)
        fixture.notify(client)
        fixture.wait_roster(client, lambda state: state["state"] == "preparing")
        deadline = time.monotonic() + 4
        while not fixture.calls and time.monotonic() < deadline:
            time.sleep(0.025)
        assert fixture.calls == ["m"]
        # Let the preparation completion commit before advancing the injected clock.
        time.sleep(0.1)
        fixture.responses["m"] = details(match_id="m", started_at=42)
        fixture.now += 5000
        a = fixture.wait_roster(client, lambda state: state["state"] == "available")
        b = fixture.roster(client, "b")
        assert a["roster"]["teams"] == b["roster"]["teams"]
        assert a["roster"]["linked_faceit_player_id"] == "p1-0"
        assert b["roster"]["linked_faceit_player_id"] == "p2-0"
        assert fixture.roster(client, "c") == a
        assert fixture.roster(client, "other")["state"] == "no_match"
        assert client.get("/api/v1/channels/b/match-roster", headers=headers("a", "viewer")).status_code == 403
        assert client.post(PATH, headers={"X-Faceit-Webhook-Token": "forged"},
                           json=event("match_status_finished")).status_code == 401
        assert fixture.roster(client)["state"] == "available"
        fixture.responses["m"] = 503
        fixture.now += 15000
        grace = fixture.wait_roster(client, lambda state: state["state"] == "temporarily_unavailable")
        assert grace["grace_remaining_ms"] == 60000
        first_failure = fixture.now
        fixture.now = first_failure + 59999
        assert fixture.roster(client)["grace_remaining_ms"] == 1
        fixture.now = first_failure + 60000
        assert fixture.roster(client)["roster"] is None
        # A real owner replacement/unlink has no effect on other channels' links.
        fixture.link(client, "a", "unrelated")
        assert fixture.roster(client)["state"] == "no_match"
        assert client.delete(endpoint("c"), headers=headers("c"), params={"expected_player_id": "p1-0"}).status_code == 200
        assert fixture.roster(client, "c")["state"] == "unconfigured"
        fixture.notify(client, "match_status_finished")
        fixture.notify(client, "match_status_ready")
        assert fixture.roster(client, "b")["state"] == "no_match"
    with TestClient(fixture.app()) as client:
        assert fixture.roster(client, "b")["state"] == "no_match"


def test_terminal_races_inflight_details_and_newer_match_advances_high_water(tmp_path):
    fixture = MatchFixture(tmp_path)
    fixture.responses["m"] = details(match_id="m", started_at=42)
    fixture.delayed = "m"
    with TestClient(fixture.app()) as client:
        fixture.link(client, "a", "p1-0")
        fixture.notify(client)
        assert fixture.entered.wait(4)
        fixture.notify(client, "match_status_aborted")
        fixture.release.set()
        assert fixture.roster(client)["roster"] is None
        fixture.responses["new"] = details(match_id="new", started_at=43)
        fixture.notify(client, match_id="new")
        fixture.wait_roster(client, lambda state: state["roster"] is not None)
        assert fixture.roster(client)["roster"]["faceit_match_id"] == "new"
        fixture.responses["equal"] = details(match_id="equal", started_at=43)
        fixture.notify(client, match_id="equal")
        deadline = time.monotonic() + 4
        while "equal" not in fixture.calls and time.monotonic() < deadline:
            time.sleep(0.025)
        assert "equal" in fixture.calls
        time.sleep(0.1)
        assert fixture.roster(client)["roster"]["faceit_match_id"] == "new"
        fixture.responses["new"] = details(match_id="new", started_at=43, teams={})
        fixture.now += 15000
        invalid = fixture.wait_roster(client, lambda state: state["state"] == "invalid_roster")
        assert invalid["roster"] is None
        fixture.responses["new"] = details(match_id="new", started_at=43)
        fixture.now += 5000
        assert fixture.wait_roster(client, lambda state: state["state"] == "available")["roster"]["faceit_match_id"] == "new"


def test_partially_superseded_match_cannot_reclaim_players_after_restart(tmp_path):
    fixture = MatchFixture(tmp_path)
    fixture.responses["m"] = details(match_id="m", started_at=42)
    newer = details(match_id="new", started_at=43)
    newer["teams"]["faction2"]["roster"] = [
        {"player_id": f"new-{i}", "nickname": f"New {i}"} for i in range(5)
    ]
    fixture.responses["new"] = newer
    with TestClient(fixture.app()) as client:
        fixture.link(client, "a", "p1-0")
        fixture.link(client, "b", "p2-0")
        fixture.notify(client)
        fixture.wait_roster(client, lambda state: state["state"] == "available")
        fixture.notify(client, match_id="new")
        fixture.wait_roster(client, lambda state: state["roster"]["faceit_match_id"] == "new")
        assert fixture.roster(client, "b")["roster"]["faceit_match_id"] == "m"
    fixture.responses["m"] = details(match_id="m", started_at=44)
    fixture.now += 15000
    with TestClient(fixture.app()) as client:
        fixture.wait_roster(client, lambda state: state["state"] == "available", "b")
        fixture.wait_roster(client, lambda state: state["state"] == "available")
        assert fixture.roster(client)["roster"]["faceit_match_id"] == "new"
        assert fixture.roster(client, "b")["roster"]["faceit_match_id"] == "m"
        fixture.notify(client, "match_status_finished", "new")
        assert fixture.roster(client)["roster"] is None
        fixture.notify(client, "match_status_ready", "m")
        fixture.now += 15000
        fixture.wait_roster(client, lambda state: state["state"] == "available", "b")
        assert fixture.roster(client)["roster"] is None
