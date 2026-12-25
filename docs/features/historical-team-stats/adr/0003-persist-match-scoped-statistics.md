---
status: Accepted
owner: "Tech Lead"
reviewers: []
updated_at: "2026-12-26"
feature_size: "S"
ticket: "roadmap step 5"
---

# 0003 — Persist match-scoped statistics

- **Status:** Accepted
- **Date:** 2026-12-26
- **Deciders:** Project owner

## Context

Viewers share the same match reference time. Repeated provider reads would compete with lifecycle verification.

## Decision drivers

- Preserve roster responsiveness and correct match identity.
- Keep verified information available through partial failure.

## Considered options

1. SQLite work and snapshots with verification priority.
2. Process memory with refetch after restart.

## Decision outcome

Reuse SQLite to retain progress and deduplicate work across viewers and restarts. Publish a frozen ten-player snapshot only after all outcomes are final.

## Consequences

- **Positive:** A restart can resume incomplete work without refreshing completed results.
- **Negative:** Schema changes, cleanup and bounded scheduling are required.
- **Neutral:** The backend remains a single deployment.

## Links

- [Specification](../spec.md)
- [SAD §4](../sad.md#4-solution-strategy)
- [Related decision](0001-extend-existing-twitch-surfaces.md)
