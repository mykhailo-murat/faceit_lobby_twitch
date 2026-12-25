import asyncio

import httpx
import pytest

from app.integrations.faceit.client import FaceitClient


def details(**changes):
    result = {
        "match_id": "match-a", "game": "cs2", "competition_type": "matchmaking",
        "status": "ONGOING", "started_at": 123,
        "teams": {
            f"faction{team}": {
                "name": f"Team {team}",
                "roster": [
                    {"player_id": f"p{team}-{i}", "nickname": f"Nick {team}-{i}"}
                    for i in range(5)
                ],
            }
            for team in (1, 2)
        },
    }
    result.update(changes)
    return result


def verify(handler, match_id="match-a", deadline=9.9):
    async def exercise():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
            client = FaceitClient(http, "fixture-key", deadline=deadline)
            assert hasattr(client, "verify_match"), "Known-match verification is missing"
            return await client.verify_match(match_id)

    return asyncio.run(exercise())


def test_match_details_uses_known_id_and_preserves_source_order():
    def handler(request):
        assert request.url.host == "open.faceit.com"
        assert request.url.raw_path == b"/data/v4/matches/match-a"
        assert request.headers["authorization"] == "Bearer fixture-key"
        return httpx.Response(200, json=details())

    result = verify(handler)
    assert result.kind == "eligible"
    assert result.started_at == 123
    assert [team.name for team in result.teams] == ["Team 1", "Team 2"]
    assert [p.player_id for p in result.teams[1].players] == [f"p2-{i}" for i in range(5)]


@pytest.mark.parametrize(("changes", "kind"), [
    ({"status": "READY", "teams": None}, "preparing"),
    ({"status": "CONFIGURING"}, "preparing"),
    ({"status": "CREATED"}, "preparing"),
    ({"status": "FINISHED", "teams": None}, "terminal"),
    ({"status": "CANCELLED", "teams": None}, "terminal"),
    ({"status": "ABORTED", "teams": None}, "terminal"),
    ({"match_id": "different"}, "unsuccessful"),
    ({"game": "csgo"}, "unsuccessful"),
    ({"competition_type": "tournament"}, "unsuccessful"),
    ({"status": "UNKNOWN"}, "unsuccessful"),
    ({"started_at": 0}, "unsuccessful"),
    ({"started_at": True}, "unsuccessful"),
    ({"teams": None}, "contradictory"),
    ({"teams": {}}, "contradictory"),
])
def test_match_outcomes(changes, kind):
    result = verify(lambda _: httpx.Response(200, json=details(**changes)))
    assert result.kind == kind
    assert not result.teams


def test_terminal_details_keep_authoritative_membership_without_a_live_roster():
    result = verify(lambda _: httpx.Response(200, json=details(status="FINISHED")))
    assert result.kind == "terminal" and not result.teams
    assert result.membership_complete and result.started_at == 123
    assert len(result.participant_ids) == 10
    insufficient = verify(lambda _: httpx.Response(200, json=details(status="FINISHED", teams=None)))
    assert insufficient.kind == "terminal" and not insufficient.membership_complete


@pytest.mark.parametrize("mutation", ["duplicate", "blank", "missing", "size"])
def test_invalid_roster_is_authoritative_contradiction(mutation):
    data = details()
    roster = data["teams"]["faction1"]["roster"]
    if mutation == "duplicate":
        roster[0]["player_id"] = roster[1]["player_id"]
    elif mutation == "blank":
        roster[0]["nickname"] = " "
    elif mutation == "missing":
        del roster[0]["nickname"]
    else:
        roster.pop()
    assert verify(lambda _: httpx.Response(200, json=data)).kind == "contradictory"


@pytest.mark.parametrize(("status", "body"), [
    (404, b"{}"), (302, b"{}"), (503, b"{}"), (200, b"invalid"), (200, b"x" * 262145),
])
def test_transport_failure_is_not_terminal(status, body):
    assert verify(lambda _: httpx.Response(status, content=body)).kind == "unsuccessful"


def test_throttle_and_timeout_are_bounded():
    result = verify(lambda _: httpx.Response(429, headers={"Retry-After": "15"}))
    assert result.kind == "unsuccessful"
    assert result.retry_after == 15

    async def slow(_):
        await asyncio.sleep(1)
        return httpx.Response(200, json=details())

    assert verify(slow, deadline=0.01).reason == "provider_timeout"



def test_extra_team_is_not_a_two_team_roster():
    data = details()
    data["teams"]["faction3"] = data["teams"]["faction1"]
    assert verify(lambda _: httpx.Response(200, json=data)).kind == "contradictory"


@pytest.mark.parametrize("status", [401, 403, 404, 429, 503])
def test_match_failure_preserves_valid_provider_retry_after(status):
    result = verify(lambda _: httpx.Response(status, headers={"Retry-After": "60"}))
    assert result.kind == "unsuccessful"
    assert result.retry_after == 60
    malformed = verify(lambda _: httpx.Response(status, headers={"Retry-After": "-1"}))
    assert malformed.retry_after is None


@pytest.mark.parametrize("body", [b"invalid", b"x" * 262145, b"{}", b"null"])
@pytest.mark.parametrize(("header", "expected"), [("60", 60), ("-1", None), (None, None)])
def test_failed_match_body_preserves_valid_retry_after(body, header, expected):
    headers = {"Retry-After": header} if header is not None else {}
    result = verify(lambda _: httpx.Response(200, content=body, headers=headers))
    assert result.kind == "unsuccessful"
    assert result.retry_after == expected


def test_failed_match_normalization_preserves_membership_and_retry_after():
    result = verify(lambda _: httpx.Response(200, json=details(started_at=None), headers={"Retry-After": "60"}))
    assert result.kind == "unsuccessful"
    assert result.reason == "invalid_start"
    assert result.membership_complete
    assert len(result.participant_ids) == 10
    assert result.retry_after == 60


@pytest.mark.parametrize("failure", [httpx.ReadError, httpx.ReadTimeout, httpx.DecodingError])
def test_failed_match_stream_preserves_retry_after(failure):
    class BrokenStream(httpx.AsyncByteStream):
        async def __aiter__(self):
            yield b"{"
            raise failure("interrupted response")

    result = verify(lambda _: httpx.Response(200, stream=BrokenStream(), headers={"Retry-After": "60"}))
    assert result.kind == "unsuccessful"
    assert result.retry_after == 60


def test_eligible_match_keeps_normal_schedule_with_retry_after():
    result = verify(lambda _: httpx.Response(200, json=details(), headers={"Retry-After": "60"}))
    assert result.kind == "eligible"
    assert result.retry_after is None
