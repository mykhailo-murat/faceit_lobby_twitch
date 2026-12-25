"""Decode a normalized provider observation recorded in the durable journal."""

import json

from app.integrations.faceit.match_details import MatchDetails, RosterPlayer, RosterTeam


def decode_observation(record: str) -> tuple[MatchDetails, int]:
    saved = json.loads(record)
    outcome = saved["outcome"]
    outcome["teams"] = tuple(RosterTeam(
        team["name"], tuple(RosterPlayer(**player) for player in team["players"]),
    ) for team in outcome["teams"])
    outcome["participant_ids"] = tuple(outcome["participant_ids"])
    return MatchDetails(**outcome), saved["observed_at"]
