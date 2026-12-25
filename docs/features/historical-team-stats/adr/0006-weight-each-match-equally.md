---
status: Accepted
owner: "Tech Lead"
reviewers: []
updated_at: "2026-12-26"
feature_size: "S"
ticket: "roadmap step 5"
---

# 0006 — Weight each match equally

- **Status:** Accepted
- **Date:** 2026-12-26
- **Deciders:** Project owner

## Context

A short game and a long game may produce different ratios. The card compares typical match performance.

## Decision drivers

- Preserve roster responsiveness and correct match identity.
- Keep verified information available through partial failure.

## Considered options

1. Average each match with equal weight.
2. Divide combined totals for ratio metrics.

## Decision outcome

Average verified per-match values and report their sample counts.

## Consequences

- **Positive:** Each contributing match has equal influence.
- **Negative:** The displayed K/D may differ from the ratio of the displayed averages.
- **Neutral:** Wins remains the share of known outcomes won.

## Links

- [Specification](../spec.md)
- [SAD §8](../sad.md#8-crosscutting-concepts)
- [Related decision](0001-extend-existing-twitch-surfaces.md)
