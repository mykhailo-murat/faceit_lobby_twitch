---
status: Accepted
owner: "Tech Lead"
reviewers: []
updated_at: "2026-12-26"
feature_size: "S"
ticket: "roadmap step 5"
---

# 0005 — Freeze the verified map pool

- **Status:** Accepted
- **Date:** 2026-12-26
- **Deciders:** Project owner

## Context

The sample records identify played maps only. A full pool is required to distinguish confirmed zero games from missing data.

## Decision drivers

- Preserve roster responsiveness and correct match identity.
- Keep verified information available through partial failure.

## Considered options

1. Versioned FACEIT matchmaking list with short names fixed at match start.
2. Use the current queue or tournament pool when available.

## Decision outcome

Use the versioned list to give each player the same comparison basis for the match.

## Consequences

- **Positive:** Unplayed maps remain visible.
- **Negative:** The list needs maintenance and a verified source.
- **Neutral:** Historical matches on other maps still contribute to recent summaries.

## Links

- [Specification](../spec.md)
- [SAD §8](../sad.md#8-crosscutting-concepts)
- [Related decision](0001-extend-existing-twitch-surfaces.md)
