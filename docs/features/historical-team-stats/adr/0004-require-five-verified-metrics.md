---
status: Accepted
owner: "Tech Lead"
reviewers: []
updated_at: "2026-12-26"
feature_size: "S"
ticket: "roadmap step 5"
---

# 0004 — Require five verified metrics

- **Status:** Accepted
- **Date:** 2026-12-26
- **Deciders:** Project owner

## Context

Four completed matches supplied 40 player records with the inputs for five metrics. Rating and Swing were absent from the sampled fields.

## Decision drivers

- Preserve roster responsiveness and correct match identity.
- Keep verified information available through partial failure.

## Considered options

1. Require Wins, K/D/A, K/D, K/R and ADR with optional verified Rating and Swing.
2. Require all seven metrics before release.

## Decision outcome

Use the verified minimum for complete histories and mark unsupported fields unavailable.

## Consequences

- **Positive:** The acceptance set is testable against recorded inputs.
- **Negative:** Rating and Swing may remain unavailable for a player or map.
- **Neutral:** The seven display positions remain stable.

## Links

- [Specification](../spec.md)
- [SAD §4](../sad.md#4-solution-strategy)
- [Related decision](0001-extend-existing-twitch-surfaces.md)
