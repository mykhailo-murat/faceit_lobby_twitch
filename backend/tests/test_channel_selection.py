import jwt
import pytest

KEY = b"fixture-preview-key-32-bytes-long"


def test_proof_expires_at_ten_minutes_and_can_be_reused():
    from app.channels.selection import PreviewProofs, SelectionError

    now = [1000.0]
    signer = PreviewProofs(KEY, clock=lambda: now[0])
    proof = signer.issue("channel-a", "player-a")
    assert proof.expires_at.timestamp() == 1600
    signer.verify(proof.token, "channel-a", "player-a")
    now[0] = 1599
    signer.verify(proof.token, "channel-a", "player-a")
    now[0] = 1600
    with pytest.raises(SelectionError):
        signer.verify(proof.token, "channel-a", "player-a")


def test_proof_rejects_tampering_purpose_and_identity_mismatch():
    from app.channels.selection import PreviewProofs, SelectionError

    signer = PreviewProofs(KEY, clock=lambda: 1000)
    proof = signer.issue("channel-a", "player-a").token
    bad_purpose = jwt.encode({"purpose": "other", "channel_id": "channel-a",
                              "player_id": "player-a", "exp": 1600}, KEY, algorithm="HS256")
    for candidate, channel, player in [
        (proof, "channel-b", "player-a"), (proof, "channel-a", "player-b"),
        (proof + "a", "channel-a", "player-a"), ("", "channel-a", "player-a"),
        (bad_purpose, "channel-a", "player-a"),
    ]:
        with pytest.raises(SelectionError):
            signer.verify(candidate, channel, player)
