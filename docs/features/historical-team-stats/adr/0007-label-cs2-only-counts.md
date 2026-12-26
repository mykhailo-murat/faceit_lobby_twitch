---
status: Accepted
owner: "Tech Lead"
reviewers: []
updated_at: "2026-12-26"
feature_size: "S"
ticket: "roadmap step 5"
---

# 0007 — Label CS2-only counts

- **Status:** Accepted
- **Date:** 2026-12-26
- **Deciders:** Project owner

## Context

Lifetime totals span two games. A missing CS:GO count can make an apparent total misleading.

## Decision drivers

- Preserve roster responsiveness and correct match identity.
- Keep verified information available through partial failure.

## Considered options

1. Display a verified CS2 count with an explicit label.
2. Show an unavailable marker whenever the combined count is unknown.

## Decision outcome

Use Matches (CS2) only when the CS2 total is verified and the CS:GO count is unavailable.

## Consequences

- **Positive:** The viewer can still see a verified lifetime count.
- **Negative:** Two labels need distinct display and test cases.
- **Neutral:** Both games are included when both counts are verified.

## Links

- [Specification](../spec.md)
- [SAD §8](../sad.md#8-crosscutting-concepts)
- [Related decision](0001-extend-existing-twitch-surfaces.md)
