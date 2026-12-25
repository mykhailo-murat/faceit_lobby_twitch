---
status: Accepted
owner: "Tech Lead"
reviewers: []
updated_at: "2026-12-26"
feature_size: "S"
ticket: "roadmap step 5"
---

# 0001 — Extend existing Twitch surfaces

- **Status:** Accepted
- **Date:** 2026-12-26
- **Deciders:** Project owner

## Context

The current EBS and React viewer already handle channel access and the two Twitch hosts. Historical cards must preserve local team selection.

## Decision drivers

- Preserve roster responsiveness and correct match identity.
- Keep verified information available through partial failure.

## Considered options

1. Existing EBS and web frontend.
2. Separate background service alongside the EBS and frontend.

## Decision outcome

Reuse both delivery surfaces and the existing EBS lifecycle.

## Consequences

- **Positive:** Both hosts share card behavior and authorization.
- **Negative:** The EBS must isolate background work from roster reads.
- **Neutral:** The broadcaster configuration stays in its existing entry.

## Links

- [Specification](../spec.md)
- [SAD §4](../sad.md#4-solution-strategy)
- [Related decision](0002-separate-team-statistics-reads.md)
