"""Lifecycle acceptance through the real EBS routes and migrated SQLite."""

import asyncio
import time
from pathlib import Path
from threading import Event

import httpx
import pytest
from alembic import command
from alembic.config import Config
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
        fixture.wait_roster(client, lambda state: state["roster"] is not None
                            and state["roster"]["faceit_match_id"] == "new")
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


@pytest.mark.parametrize("status", ["UNAVAILABLE", "FINISHED", "READY", "INVALID", "MEMBERSHIP"])
def test_unpublished_verification_result_fences_authorized_roster(tmp_path, status, monkeypatch):
    from app.matches.intake_repository import MatchWriteFailed
    from app.matches.models import Match

    fixture = MatchFixture(tmp_path)
    fixture.responses["m"] = details(match_id="m", started_at=42)
    other = details(match_id="other", started_at=43)
    for team in other["teams"].values():
        for player in team["roster"]:
            player["player_id"] = "other-" + player["player_id"]
    fixture.responses["other"] = other
    app = fixture.app()
    with TestClient(app) as client:
        fixture.link(client, "a", "p1-0")
        fixture.link(client, "b", "p2-0")
        fixture.link(client, "other", "other-p1-0")
        fixture.notify(client)
        fixture.notify(client, match_id="other")
        fixture.wait_roster(client, lambda state: state["state"] == "available")
        fixture.wait_roster(client, lambda state: state["state"] == "available", "other")
        scheduler = app.state.match_scheduler
        original_complete = scheduler.verification.complete
        blocked = Event()
        release = Event()

        def fail_completion(claim, outcome, observed_at):
            if claim.match_id == "m" and not release.is_set():
                blocked.set()
                raise MatchWriteFailed()
            return original_complete(claim, outcome, observed_at)

        monkeypatch.setattr(scheduler.verification, "complete", fail_completion)
        if status == "UNAVAILABLE":
            fixture.responses["m"] = 503
        elif status == "INVALID":
            fixture.responses["m"] = details(match_id="m", teams={})
        elif status == "MEMBERSHIP":
            data = details(match_id="m")
            data["teams"]["faction1"]["roster"][0]["player_id"] = "replacement"
            fixture.responses["m"] = data
        else:
            fixture.responses["m"] = details(match_id="m", status=status)
        fixture.now += 15000
        assert blocked.wait(4)
        observed_at = fixture.now
        first = fixture.roster(client)
        if status == "UNAVAILABLE":
            assert first["state"] == "temporarily_unavailable"
            assert first["grace_remaining_ms"] == 60000
            assert first["grace_started_at_ms"] == observed_at
            fixture.now = observed_at + 59999
            assert fixture.roster(client)["grace_remaining_ms"] == 1
            fixture.now += 1
            assert fixture.roster(client)["roster"] is None
            assert fixture.roster(client, "b")["roster"] is None
            assert fixture.roster(client, "other")["state"] == "available"
            release.set()
            deadline = time.monotonic() + 4
            while time.monotonic() < deadline:
                with app.state.session_factory() as session:
                    if session.get(Match, "m").first_failure_at_ms is not None:
                        assert session.get(Match, "m").first_failure_at_ms == observed_at
                        break
                time.sleep(0.025)
            else:
                raise AssertionError("Original failure time was not persisted")
            assert fixture.roster(client)["roster"] is None
            fixture.responses["m"] = details(match_id="m")
            fixture.now += 30000
            fixture.wait_roster(client, lambda state: state["state"] == "available")
        else:
            assert first["roster"] is None
            assert first["state"] == ("no_match" if status == "FINISHED" else "invalid_roster")
            if status == "MEMBERSHIP":
                assert fixture.roster(client, "b")["state"] == "available"
            else:
                assert fixture.roster(client, "b")["roster"] is None
            assert fixture.roster(client, "other")["state"] == "available"
            if status == "FINISHED":
                fixture.notify(client, "match_status_finished")
            release.set()
            fixture.now += 1
            assert fixture.roster(client)["roster"] is None
    if status == "FINISHED":
        with TestClient(fixture.app()) as client:
            assert fixture.roster(client)["roster"] is None


@pytest.mark.parametrize("observation_saved", [False, True])
def test_abandoned_unpublished_terminal_is_hidden_on_restart_until_rechecked(
        tmp_path, monkeypatch, observation_saved):
    from app.matches.intake_repository import MatchCommitUnknown

    fixture = MatchFixture(tmp_path)
    fixture.responses["m"] = details(match_id="m")
    app = fixture.app()
    with TestClient(app) as client:
        fixture.link(client, "a", "p1-0")
        fixture.notify(client)
        fixture.wait_roster(client, lambda state: state["state"] == "available")
        blocked = Event()

        def fail_completion(*_):
            blocked.set()
            raise MatchCommitUnknown()

        method = "complete" if observation_saved else "record_observation"
        monkeypatch.setattr(app.state.match_scheduler.verification, method, fail_completion)
        fixture.responses["m"] = details(match_id="m", status="FINISHED")
        fixture.now += 15000
        assert blocked.wait(4)
        assert fixture.roster(client)["state"] == "no_match"

    fixture.delayed = "m"
    with TestClient(fixture.app()) as client:
        if observation_saved:
            # The journal can replay the already confirmed terminal fact.
            assert fixture.roster(client)["state"] == "no_match"
            assert not fixture.entered.is_set()
            assert fixture.calls == ["m", "m"]
        else:
            assert fixture.entered.wait(4)
            try:
                assert fixture.roster(client)["roster"] is None
            finally:
                fixture.release.set()
            fixture.wait_roster(client, lambda state: state["state"] == "no_match")


@pytest.mark.parametrize("old_start,expected", [(42, "new"), (43, "old")])
def test_late_discovered_match_keeps_reliable_precedence(tmp_path, old_start, expected):
    fixture = MatchFixture(tmp_path)
    newer = details(match_id="new", started_at=43)
    newer["teams"]["faction2"]["roster"] = [
        {"player_id": f"new-{i}", "nickname": f"New {i}"} for i in range(5)
    ]
    fixture.responses["new"] = newer
    fixture.responses["old"] = details(match_id="old", started_at=old_start)
    with TestClient(fixture.app()) as client:
        fixture.link(client, "a", "p1-0")
        fixture.link(client, "b", "p2-0")
        fixture.notify(client, match_id="new")
        fixture.wait_roster(client, lambda state: state["roster"] is not None)
        fixture.notify(client, match_id="old")
        fixture.wait_roster(client, lambda state: state["roster"] is not None, "b")
        assert fixture.roster(client)["roster"]["faceit_match_id"] == "new"
        assert fixture.roster(client, "b")["roster"]["faceit_match_id"] == "old"

    fixture.responses["old"] = details(match_id="old", started_at=44)
    fixture.now += 15000
    with TestClient(fixture.app()) as client:
        fixture.wait_roster(client, lambda state: state["roster"] is not None, "b")
        fixture.wait_roster(client, lambda state: state["roster"] is not None)
        assert fixture.roster(client)["roster"]["faceit_match_id"] == expected
        assert fixture.roster(client, "b")["roster"]["faceit_match_id"] == "old"
        if old_start < 43:
            fixture.notify(client, "match_status_finished", "new")
            assert fixture.roster(client)["roster"] is None
            assert fixture.roster(client, "b")["roster"]["faceit_match_id"] == "old"


@pytest.mark.parametrize("journal_unavailable,restart_terminal", [(False, False), (False, True), (True, False)])
def test_unpublished_newer_match_cannot_restore_old_on_restart(
        tmp_path, monkeypatch, journal_unavailable, restart_terminal):
    from sqlalchemy import event as sql_event
    from sqlalchemy.exc import SQLAlchemyError

    from app.matches.intake_repository import MatchWriteFailed

    fixture = MatchFixture(tmp_path)
    fixture.responses["m"] = details(match_id="m", started_at=42)
    newer = details(match_id="new", started_at=43)
    newer["teams"]["faction2"]["roster"] = [
        {"player_id": f"new-{i}", "nickname": f"New {i}"} for i in range(5)
    ]
    fixture.responses["new"] = newer
    app = fixture.app()
    with TestClient(app) as client:
        fixture.link(client, "a", "p1-0")
        fixture.link(client, "b", "p2-0")
        fixture.notify(client)
        fixture.wait_roster(client, lambda state: state["state"] == "available")
        scheduler = app.state.match_scheduler
        original_complete = scheduler.verification.complete

        def fail_completion(claim, outcome, observed_at, *args):
            if claim.match_id == "new":
                raise MatchWriteFailed()
            return original_complete(claim, outcome, observed_at, *args)

        monkeypatch.setattr(scheduler.verification, "complete", fail_completion)
        fixture.delayed = "new"
        fixture.notify(client, match_id="new")
        assert fixture.entered.wait(4)
        if journal_unavailable:
            with app.state.session_factory() as session:
                engine = session.get_bind()

            def fail_work_write(_connection, _cursor, statement, *_):
                if statement.upper().startswith("UPDATE MATCH_VERIFICATION_WORK"):
                    raise SQLAlchemyError("injected observation write failure")

            sql_event.listen(engine, "before_cursor_execute", fail_work_write)
        fixture.release.set()
        deadline = time.monotonic() + 4
        while scheduler.storage_failures == 0 and time.monotonic() < deadline:
            time.sleep(0.025)
        assert scheduler.storage_failures > 0
        assert fixture.roster(client)["roster"] is None
        assert fixture.roster(client, "b")["roster"]["faceit_match_id"] == "m"

    fixture.entered.clear()
    fixture.release.clear()
    if restart_terminal:
        fixture.responses["new"] = details(match_id="new", status="FINISHED")
    with TestClient(fixture.app()) as client:
        assert fixture.entered.wait(4)
        try:
            assert fixture.roster(client)["roster"] is None
            unaffected = fixture.roster(client, "b")
            if journal_unavailable:
                # Without a durable observation, membership is unknown until recheck.
                assert unaffected["roster"] is None
            else:
                assert unaffected["roster"]["faceit_match_id"] == "m"
        finally:
            fixture.release.set()
        if restart_terminal:
            fixture.wait_roster(client, lambda state: state["state"] == "no_match")
        else:
            assert fixture.wait_roster(client, lambda state: state["roster"] is not None)["roster"]["faceit_match_id"] == "new"
            fixture.notify(client, "match_status_finished", "new")
        assert fixture.roster(client)["roster"] is None
        assert fixture.roster(client, "b")["roster"]["faceit_match_id"] == "m"


@pytest.mark.parametrize("journal_saved,terminal_failure", [
    (True, None), (False, None), (False, "rollback"), (False, "commit_unknown"),
])
def test_terminal_callback_preserves_observed_newer_match_precedence(
        tmp_path, monkeypatch, journal_saved, terminal_failure):
    from sqlalchemy.exc import SQLAlchemyError
    from sqlalchemy.orm import Session, sessionmaker

    from app.matches.intake_repository import IntakeRepository, MatchWriteFailed
    from app.matches.models import Match, PlayerMatchSelection

    fixture = MatchFixture(tmp_path)
    fixture.responses["m"] = details(match_id="m", started_at=42)
    newer = details(match_id="new", started_at=43)
    newer["teams"]["faction2"]["roster"] = [
        {"player_id": f"new-{i}", "nickname": f"New {i}"} for i in range(5)
    ]
    fixture.responses["new"] = newer
    app = fixture.app()
    blocked = Event()
    write_available = Event()
    with TestClient(app) as client:
        fixture.link(client, "a", "p1-0")
        fixture.link(client, "b", "p2-0")
        fixture.notify(client)
        fixture.wait_roster(client, lambda state: state["state"] == "available")
        scheduler = app.state.match_scheduler
        failing_method = "complete" if journal_saved else "record_observation"
        original_write = getattr(scheduler.verification, failing_method)

        def fail_write(claim, outcome, observed_at, *args):
            if claim.match_id == "new" and not write_available.is_set():
                blocked.set()
                raise MatchWriteFailed()
            return original_write(claim, outcome, observed_at, *args)

        monkeypatch.setattr(scheduler.verification, failing_method, fail_write)
        fixture.notify(client, match_id="new")
        assert blocked.wait(4)
        assert fixture.roster(client)["roster"] is None
        assert fixture.roster(client, "b")["roster"]["faceit_match_id"] == "m"

        if terminal_failure is not None:
            class FailingTerminalSession(Session):
                def flush(self, *args, **kwargs):
                    terminal_changed = any(isinstance(row, Match) and row.lifecycle_state == "finished"
                                           for row in self.dirty)
                    super().flush(*args, **kwargs)
                    if terminal_failure == "rollback" and terminal_changed:
                        raise SQLAlchemyError("injected terminal write failure")

                def commit(self):
                    super().commit()
                    if terminal_failure == "commit_unknown":
                        raise SQLAlchemyError("injected terminal commit reporting failure")

            original_intake = app.state.match_intake
            with app.state.session_factory() as session:
                failing_sessions = sessionmaker(session.get_bind(), class_=FailingTerminalSession)
            try:
                app.state.match_intake = IntakeRepository(failing_sessions)
                denied = client.post(PATH, headers=HEADERS, json=event("match_status_finished", "new"))
                assert denied.status_code == 503
                assert fixture.roster(client)["roster"] is None
                assert fixture.roster(client, "b")["roster"]["faceit_match_id"] == "m"
                with app.state.session_factory() as session:
                    match = session.get(Match, "new")
                    selection = session.get(PlayerMatchSelection, "p1-0")
                    expected = ("discovered", "m", 42) if terminal_failure == "rollback" else (
                        "finished", "new", 43,
                    )
                    assert (match.lifecycle_state, selection.latest_faceit_match_id,
                            selection.latest_started_at) == expected
            finally:
                app.state.match_intake = original_intake

        fixture.notify(client, "match_status_finished", "new")
        fixture.notify(client, "match_status_finished", "new")
        assert fixture.roster(client)["roster"] is None
        assert fixture.roster(client, "b")["roster"]["faceit_match_id"] == "m"
        write_available.set()
        deadline = time.monotonic() + 4
        while scheduler.pending_result is not None and time.monotonic() < deadline:
            time.sleep(0.025)
        assert scheduler.pending_result is None
        assert fixture.roster(client)["roster"] is None

    fixture.responses["m"] = details(match_id="m", started_at=44)
    fixture.now += 15000
    with TestClient(fixture.app()) as client:
        assert fixture.roster(client)["roster"] is None
        fixture.wait_roster(client, lambda state: state["state"] == "available", "b")
        assert fixture.roster(client)["roster"] is None
        assert fixture.roster(client, "b")["roster"]["faceit_match_id"] == "m"


def test_abandoned_candidate_recovers_through_api_without_new_notification(tmp_path):
    from app.matches.models import MatchVerificationWork

    fixture = MatchFixture(tmp_path)
    fixture.responses["m"] = details(match_id="m", started_at=42)
    fixture.delayed = "new"
    with TestClient(fixture.app()) as client:
        fixture.link(client, "a", "p1-0")
        fixture.notify(client)
        fixture.wait_roster(client, lambda state: state["state"] == "available")
        fixture.notify(client, match_id="new")
        assert fixture.entered.wait(4)

    fixture.delayed = None
    restarted = fixture.app()
    with TestClient(restarted) as client:
        for failure_count, interval in enumerate((5000, 10000, 20000, 30000), 1):
            deadline = time.monotonic() + 4
            while time.monotonic() < deadline:
                with restarted.state.session_factory() as session:
                    work = session.get(MatchVerificationWork, "new")
                    if work.consecutive_failures == failure_count:
                        assert work.next_due_at_ms == fixture.now + interval
                        break
                time.sleep(0.025)
            else:
                raise AssertionError("Missing expected recovery attempt")
            assert fixture.roster(client)["roster"] is None
            if failure_count == 4:
                fixture.responses["new"] = details(match_id="new", started_at=43)
            fixture.now += interval
        assert fixture.wait_roster(client, lambda state: state["roster"] is not None)["roster"]["faceit_match_id"] == "new"


@pytest.mark.parametrize("upgrade_from_0006", [False, True])
def test_full_overlap_equal_start_can_be_rechecked_after_later_event(tmp_path, upgrade_from_0006):
    from app.matches.models import MatchVerificationWork

    fixture = MatchFixture(tmp_path)
    fixture.responses["m"] = details(match_id="m", started_at=42)
    fixture.responses["equal"] = details(match_id="equal", started_at=42)
    app = fixture.app()
    with TestClient(app) as client:
        fixture.link(client, "a", "p1-0")
        fixture.link(client, "b", "p2-0")
        fixture.notify(client)
        fixture.wait_roster(client, lambda state: state["state"] == "available")
        fixture.notify(client, match_id="equal")
        deadline = time.monotonic() + 4
        while time.monotonic() < deadline:
            with app.state.session_factory() as session:
                work = session.get(MatchVerificationWork, "equal")
                if work.last_outcome == "eligible":
                    break
            time.sleep(0.025)
        else:
            raise AssertionError("Equal-start result was not completed")
        assert fixture.roster(client)["roster"]["faceit_match_id"] == "m"
        assert fixture.roster(client, "b")["roster"]["faceit_match_id"] == "m"
        fixture.notify(client, match_id="equal")
        assert fixture.calls.count("equal") == 1

    if upgrade_from_0006:
        config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
        config.attributes["database_url"] = fixture.url
        command.downgrade(config, "0006")
        command.upgrade(config, "head")

    fixture.responses["equal"] = details(match_id="equal", started_at=43)
    with TestClient(fixture.app()) as client:
        assert fixture.roster(client)["roster"]["faceit_match_id"] == "m"
        fixture.notify(client, "match_status_ready", "equal", event_id="later")
        state = fixture.wait_roster(client, lambda value: value["roster"] is not None
                                    and value["roster"]["faceit_match_id"] == "equal")
        assert state["roster"]["faceit_match_id"] == "equal"
        assert fixture.roster(client, "b")["roster"]["faceit_match_id"] == "equal"
