from importlib.util import find_spec

import pytest


def normalizer():
    assert find_spec("app.integrations.faceit.notifications") is not None, "Notification normalizer missing"
    from app.integrations.faceit.notifications import normalize_notification
    return normalize_notification


def event(name="match_object_created", **metadata):
    return {"event": name, "payload": {"id": "match-a"}, **metadata}


def test_retries_preserve_receipt_identity():
    normalize = normalizer()
    first = normalize(event(event_id="e1", retry_count=0))
    retry = normalize(event(event_id="e1", retry_count=1, transaction_id="different"))
    assert first.event_key == retry.event_key
    assert first.event_key != normalize(event(event_id="e2")).event_key
    assert first.event_key != normalize(event("match_status_ready", event_id="e1")).event_key
    assert first.match_id == "match-a"
    assert first.participant_ids == ()


def test_timestamp_and_conservative_fallback_identity():
    normalize = normalizer()
    a = normalize(event(timestamp="2026-12-20T12:00:00Z"))
    b = normalize(event(timestamp="2026-12-20T13:00:00+01:00"))
    assert a.source_timestamp_ms == b.source_timestamp_ms
    assert a.event_key == b.event_key
    assert a.event_key != normalize(event(timestamp="2026-12-20T12:00:01Z")).event_key
    assert normalize(event()).event_key == normalize(event(retry_count=4)).event_key


@pytest.mark.parametrize("status", ["finished", "cancelled", "aborted"])
def test_terminal_requires_no_teams(status):
    normalize = normalizer()
    data = event("match_status_" + status)
    data["payload"]["teams"] = ["unusable", {}, None]
    result = normalize(data)
    assert result.terminal_state == status
    assert result.participant_ids == ()


def test_hints_are_positive_and_deduplicated():
    normalize = normalizer()
    data = event("match_status_ready")
    data["payload"]["teams"] = [
        {"roster": [{"id": "p1"}, {"id": ""}, {"id": "p2"}, {"id": "p1"}, 1]},
        {"roster": [{"id": "p3"}]},
        {"roster": "invalid"},
    ]
    assert normalize(data).participant_ids == ("p1", "p2", "p3")
    assert normalize({"event": "demo_ready", "payload": None}) is None


@pytest.mark.parametrize("data", [
    None, [], {}, {"event": " "}, event(payload={}), event(payload={"id": " "}),
    event(payload={"id": "x" * 257}), event(event_id=" "), event(event_id=None),
    event(timestamp="2026-12-20"), event(timestamp="2026-12-20T12:00:00"),
    event(timestamp="2026-12-20T12:00:00+00:60"),
    event(transaction_id=3), event(retry_count=True), event(retry_count=-1),
    event(version=None),
])
def test_malformed_supported_envelope(data):
    normalize = normalizer()
    with pytest.raises(ValueError):
        normalize(data)
