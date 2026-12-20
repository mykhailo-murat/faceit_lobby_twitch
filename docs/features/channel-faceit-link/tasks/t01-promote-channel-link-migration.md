---
id: T1
title: "Promote and verify the channel-link Alembic migration"
layer: "migration"
deps: []
blocks: ["T2"]
acs: ["AC-08","AC-14"]
files_hint: ["docs/features/channel-faceit-link/migrations/01_create_channel_links.up.sql","docs/features/channel-faceit-link/migrations/01_create_channel_links.down.sql","backend/tests/test_migrations.py"]
owner: "Backend Lead"
estimate: "4h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T1 — Promote and verify the channel-link Alembic migration

## Place in the sequence

- **Blocked by:** —.
- **Blocks:** T2 — Map the channel-link entity and persist atomic upserts.
- **Wave:** 1.
- **Lane:** Own lane; can run in parallel with independent tasks.

## Why (user story)

> **As a** Broadcaster
> **I want** to see the current link state whenever I return to the configuration view
> **So that** I can tell which profile is associated with my channel and understand its testing prerequisites.
— `spec.md §4, US-03, verbatim` · full text: [spec.md](../spec.md)

> **As a** Broadcaster
> **I want** to remove the saved link from my channel
> **So that** the channel stops being associated with that player until I configure another profile.
— `spec.md §4, US-05, verbatim` · full text: [spec.md](../spec.md)

The schema revision provides durable channel-scoped association storage and a reversible deployment boundary.

## Inlined context

> The agreed approach is a nickname lookup with a profile preview followed by explicit confirmation. Each Twitch channel can have one saved FACEIT profile, and the same profile may be linked to multiple channels independently. A broadcaster can replace or unlink the profile later. A valid profile can be saved during testing regardless of its match-event enrollment, and the configuration presents the same general enrollment prerequisite for every linked profile.
— `spec.md §1, agreed approach, verbatim` · full text: [spec.md](../spec.md)

> migrations/versions/                 Alembic schema revisions
— `sad.md §5, module responsibilities, abridged` · full text: [sad.md](../sad.md)

> | Association integrity | 100% of successful saves survive service restart, with one effective link per channel | Persistence, duplicate confirmation, concurrent selection and restart tests |
— `spec.md §6, Association integrity, verbatim` · full text: [spec.md](../spec.md)

> | Persistence and concurrency | Channel ID as unique key, no uniqueness on FACEIT Player ID. Atomic upsert, conditional unlink by channel and confirmed Player ID, current read after stale operation. Last successful commit determines current state. Use application session factory with a short transaction per write. | ADR 0002 |
— `sad.md §8, Persistence and concurrency, verbatim` · full text: [sad.md](../sad.md)

> **Chosen:** Single current row. Store the opaque Twitch channel ID, stable FACEIT Player ID and last confirmed canonical display information. Use an atomic SQLite-backed upsert keyed by channel ID and a conditional unlink keyed by channel ID and the explicitly confirmed Player ID. Read a different current association on a stale removal. Return success only after commit. A missing row represents a successfully checked unconfigured channel. A same-ID reconfirmation refreshes saved display data without creating a second link.
— `adr/0002-store-one-current-link-per-channel.md §Decision outcome, ADR 0002, verbatim` · full text: [0002-store-one-current-link-per-channel.md](../adr/0002-store-one-current-link-per-channel.md)

> | SQLite concurrent writes or persistent-disk failure | Medium | Exercise concurrent saves and restart using real temporary-file SQLite. Review backups and durable volume before hosted testing and revisit SQLite if measurements fail or scaling topology changes. | Tech Lead |
— `sad.md §11, SQLite concurrent writes, verbatim` · full text: [sad.md](../sad.md)

**Fallback:** if a slice is insufficient or contradicts the code, read its full named artifact and follow it. The upstream artifact is authoritative.

## Data delta

| Column | Type | Constraints | Change |
|---|---|---|---|
| `twitch_channel_id` | TEXT | PRIMARY KEY, NOT NULL | added |
| `faceit_player_id` | TEXT | NOT NULL | added |
| `faceit_nickname` | TEXT | NOT NULL | added |
| `faceit_profile_url` | TEXT | NOT NULL | added |
— `data-model.md §Entities, channel_links table, abridged` · full text: [data-model.md](../data-model.md)

> | Primary key index (automatically managed by SQLite) | `twitch_channel_id` | Flow 3 read/reconciliation, Flows 2 and 4 channel-keyed upsert, Flows 5 and 6 conditional delete and current-row read; AC-07–AC-09, AC-10b, AC-13–AC-14b, AC-17. |
> A channel-key lookup already identifies at most one row, so the expected Player ID predicate in unlink is applied to that record. The detailed flows contain no current query by FACEIT Player ID alone. No additional index or FK index is required for this increment. Reassess indexes when the match feature defines its own access patterns.
— `data-model.md §Indexes, channel-key access, verbatim` · full text: [data-model.md](../data-model.md)

Staged input: [up](../migrations/01_create_channel_links.up.sql) and [down](../migrations/01_create_channel_links.down.sql). Promote equivalent DDL during implementation to an actual Alembic Python revision using the then-current head.
— `data-model.md §Staged migrations, 01_create_channel_links, abridged` · full text: [data-model.md](../data-model.md)

## API contract

Internal — no API surface.

## Acceptance criteria

### AC-08 — happy

> **Given** a Broadcaster has successfully saved a channel link
> **When** the Broadcaster returns on another configuration session or after a service restart
> **Then** the configuration displays the saved profile association and the general testing prerequisite for live match tracking.
— `spec.md §5, AC-08, verbatim` · full text: [spec.md](../spec.md)

### AC-14 — happy

> **Given** a Broadcaster has a saved channel link
> **When** the Broadcaster confirms that the profile should be unlinked
> **Then** the channel becomes unconfigured, subsequent match lookups have no selected profile, and the unconfigured state persists after restart.
— `spec.md §5, AC-14, verbatim` · full text: [spec.md](../spec.md)

## Checklist

- [ ] Inspect the actual Alembic head and promote the feature-local SQL pair as the next conventional Python revision under `backend/migrations/versions/` with upgrade and downgrade. Preserve the baseline.
- [ ] Implement the same four non-null TEXT columns and the channel primary key, with no unique Player ID constraint, seeds or extra history.
- [ ] Extend `backend/tests/test_migrations.py` to assert the actual new revision, schema types/constraints and upgrade → downgrade → re-upgrade on temporary SQLite files, including existing health boot.

## Edge cases

| Case | Behaviour |
|---|---|
| Prior revision already exists | Detect the actual head and assign the next revision; avoid a hardcoded revision number. |
| Downgrade/reapply on disposable DB | Table and its implicit primary index disappear, then recreate the empty schema. |
| SQLite TEXT primary key null | Explicit NOT NULL rejects SQL NULL; duplicate channel IDs fail. |

## Definition of Done

- [ ] Alembic migration integration tests pass on disposable SQLite for baseline upgrade, downgrade, reapply, mandatory TEXT fields and unique channel key.
- [ ] Focused tests introduced for the behavior in this task pass through normal entry points or the relevant unit boundary.
- [ ] All inlined hard rules continue to hold.
- [ ] Applicable project build, lint and test gates are green.
