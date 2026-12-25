---
status: Accepted
owner: "Tech Lead"
reviewers: []
updated_at: "2026-12-26"
feature_size: "S"
ticket: "roadmap step 5"
---

# 0002 — Separate team statistics reads

- **Status:** Accepted
- **Date:** 2026-12-26
- **Deciders:** Project owner

## Context

The roster contract uses exact keys and the panel must be visible while statistics load.

## Decision drivers

- Preserve roster responsiveness and correct match identity.
- Keep verified information available through partial failure.

## Considered options

1. Separate selected-team read with background preparation.
2. Include both teams in the existing roster response.

## Decision outcome

Keep the selected-team read for published snapshots. A separate channel-scoped availability projection exposes preparation and publication without changing the legacy roster response.

## Consequences

- **Positive:** The viewer only retrieves the selected team.
- **Negative:** The client must correlate and cancel outstanding reads.
- **Neutral:** The existing roster polling cadence remains in force.

## Links

- [Specification](../spec.md)
- [SAD §4](../sad.md#4-solution-strategy)
- [Related decision](0001-extend-existing-twitch-surfaces.md)
