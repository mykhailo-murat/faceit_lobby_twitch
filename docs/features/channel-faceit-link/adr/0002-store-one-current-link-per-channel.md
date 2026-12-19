---
status: Accepted
owner: "Tech Lead"
reviewers: ["Project owner"]
updated_at: "2026-12-19"
feature_size: "M"
ticket: ""
---

# 0002 — Store one current link per Twitch channel

- **Status:** Accepted
- **Date:** 2026-12-19
- **Deciders:** Project owner and Tech Lead

## Context

Each Twitch channel needs one durable association. Multiple channels may independently choose the same FACEIT Player ID. Successful saves have last-recorded-wins semantics and unlink must protect a different current profile.

## Decision drivers

- Spec AC-07, AC-08, AC-09, AC-13, AC-14b and AC-17 require stable identity, unique association and channel isolation.
- Spec §6 requires 100% successful saves survive restart and 100% confirmed failed or canceled operations preserve the association.
- Project ADR 0003 establishes SQLite and SQLAlchemy.

## Considered options

1. **Single current row per channel.** Use the channel ID as the key and atomically change or delete the effective association.
2. **Versioned link rows with an active marker.** Retain previous associations and maintain an invariant of one active record per channel.

## Decision outcome

**Chosen:** Single current row. Store the opaque Twitch channel ID, stable FACEIT Player ID and last confirmed canonical display information. Use an atomic SQLite-backed upsert keyed by channel ID and a conditional unlink keyed by channel ID and the explicitly confirmed Player ID. Read a different current association on a stale removal. Return success only after commit. A missing row represents a successfully checked unconfigured channel. A same-ID reconfirmation refreshes saved display data without creating a second link.

## Consequences

**Positive**

- A database-level key enforces one effective link per channel under concurrent writes.
- Profile identity and display metadata update in the same transaction.
- No retained historical associations are needed to produce current state.

**Negative**

- Previous associations are overwritten or removed, so historical configuration cannot be reconstructed from this table.
- SQLite serializes writes and requires measured contention testing.

**Neutral**

- The data-model stage defines column details and Alembic migration, with no unique constraint on the FACEIT Player ID.

## Links

- [Specification](../spec.md) AC-07–AC-09, AC-13–AC-14b, AC-17
- [SAD](../sad.md) §4, §5, §8
- [Related ADR](0004-bound-asynchronous-faceit-verification.md)
- [Project SQLite decision](../../../adr/0003-start-with-sqlite.md)
- [SQLAlchemy SQLite dialect](https://docs.sqlalchemy.org/en/20/dialects/sqlite.html)
