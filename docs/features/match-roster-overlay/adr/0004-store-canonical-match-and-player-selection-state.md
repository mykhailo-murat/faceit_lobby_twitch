---
status: Accepted
owner: "Tech Lead"
reviewers: ["Tech Lead", "Security Lead"]
updated_at: "2026-12-20"
feature_size: "M"
ticket: "match-roster-overlay"
---

# 0004 — Store canonical match and player selection state

- **Status:** Accepted
- **Date:** 2026-12-20
- **Deciders:** Project owner and Tech Lead
## Context

The existing channel link has one Twitch channel key and a chosen FACEIT Player ID; the same player may appear in many independent links. A discovered match has two five-player teams. Selection is per player, because a match that is superseded for one participant may remain eligible for another. Terminal evidence and precedence must survive duplicate or delayed events.

## Decision drivers

- Spec AC-07, AC-07b, AC-08, AC-11, AC-12b and AC-13 set precedence, invalidation, channel linkage, temporary failure and shared-roster invariants.
- Existing SQLite/Alembic and channel-link transaction architecture in SAD §2.
- Viewer reads need the currently effective link and correct roster as one consistent snapshot.

## Considered options

1. **Canonical match state and per-player current selection/high-water.** Store one match roster, then resolve each channel through its current saved Player ID with durable player precedence.
2. **Materialized roster snapshot per Twitch channel.** Simplifies a read but duplicates roster state and requires fan-out and invalidation whenever player membership, match or channel link changes.

## Decision outcome

**Chosen:** Option 1, confirmed by the project owner. Use the existing SQLite database and shared transaction factory. Model canonical match state, accepted normalized receipts/due verification work, ordered match teams and player membership, and per-player latest-confirmed match/start high-water state. The detailed tables, constraints and migrations belong to data-model. Store two explicit source team positions (observed `faction1` and `faction2`) and ten unique Player IDs / nonempty nicknames from complete eligible match details. Match eligibility includes confirmed `ONGOING` gameplay, reliable positive start time, valid CS2 matchmaking scope, expected match ID and valid two-team structure. The linked Player ID must occur in the selected roster. Preserve source group and player ordering rather than deriving it from nickname or in-game side.

Set player selection from eligible matches by reliable gameplay start, never event receipt time. For emergency recovery of a lost eligible observation, a terminal response with complete trusted participant identities and reliable gameplay start can reconcile terminal high-water to prevent an older roster from returning; it never makes a terminal match eligible. A newer confirmed match advances that player's high-water even if the previous match has not ended. Equal/unknown start ordering does not replace a still-eligible existing selection. Even with complete participant overlap, equal-start candidates are indeterminate and can be reverified after a genuinely later relevant event within the ordinary candidate budget. Permanent fences apply to reliably older or actually displaced identities; existing durable fences remain authoritative. On upgrade from 0006, migration 0007 uses the same strict start comparison as 0008. An equal or unknown start alone cannot establish displacement. Preserve the high-water after terminal outcome, removal or invalidity so an older match cannot be restored. A match-wide terminal outcome disqualifies it for every player, but supersession is player-specific. A valid later verification may recover the same selected match after temporary failure or structural invalidation, provided it is still the latest selection and nonterminal. A successful newer contradictory membership result invalidates the affected player's roster selection without erasing high-water; a structurally invalid match invalidates visibility for all affected participants. A match details identity mismatch is not trusted as evidence of membership.

Apply each verification in a short transaction under generation and domain-order predicates; never hold a transaction across provider I/O. The read path derives its result from the **current** `channel_links.faceit_player_id`, player's latest selection, canonical match, membership, terminal state and freshness. Read these as one consistent database snapshot; no channel-specific roster copies or cross-module callback to invalidate a link are required. Link removal/replacement takes effect through subsequent reads. Candidate and active work may exist without current linked channels, so later links can use already known eligible player selections. Keep terminal tombstones and player high-water through the MVP; production retention is a later bounded-policy decision.

## Consequences

- **Positive** — Atomic, shared roster state and current-link joins protect independently linked channels; terminal and supersession ordering survive EBS restart and out-of-order events.
- **Negative** — More relational state and precedence checks than a channel snapshot; migration, rollback, invalidation and out-of-order concurrency tests are essential.
- **Neutral** — No database engine change; review indexes and write contention using actual match/read measurements. A later retention policy must preserve anti-resurrection invariants.

## Links

- [Spec AC-07–AC-13](../spec.md) · [SAD §4–5](../sad.md#4-solution-strategy)
- [Project SQLite ADR](../../../adr/0003-start-with-sqlite.md) · [Existing channel-link ADR](../../channel-faceit-link/adr/0002-store-one-current-link-per-channel.md)
- [ADR 0003](0003-persist-notifications-before-acknowledging-delivery.md) · [ADR 0005](0005-schedule-bounded-match-verification-in-ebs.md)
