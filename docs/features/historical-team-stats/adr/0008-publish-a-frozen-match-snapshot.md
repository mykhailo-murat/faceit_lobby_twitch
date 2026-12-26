---
status: Accepted
owner: "Tech Lead"
reviewers: []
updated_at: "2026-12-26"
feature_size: "S"
ticket: "roadmap step 5"
---

# 0008 — Publish a frozen match snapshot

- **Status:** Accepted
- **Date:** 2026-12-26
- **Deciders:** Project owner

## Context

The product owner replaced the earlier rules for live roster changes and terminal clearing. The enriched viewer needs a single stable snapshot for all viewers.

## Decision drivers

- Preserve roster responsiveness and correct match identity.
- Keep verified information available through partial failure.

## Considered options

1. Prepare candidates early and publish both teams together after confirmation and final outcomes.
2. Show the new lineup immediately and progressively fill each card.

## Decision outcome

Freeze the first confirmed lineup and keep the last published snapshot through substitution, cancellation and completion. Clear on new confirmation, link or access change. Show match-level loading during preparation.

## Consequences

- **Positive:** All viewers see one consistent lineup and history window.
- **Negative:** A slow provider can delay publication. Bounded attempts must settle missing fields as unavailable.
- **Neutral:** The legacy roster contract remains independent.

## Links

- [Specification](../spec.md)
- [SAD §4](../sad.md#4-solution-strategy)
- [Related decision](0001-extend-existing-twitch-surfaces.md)
