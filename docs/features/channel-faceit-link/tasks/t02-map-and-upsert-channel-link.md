---
id: T2
title: "Map the channel-link entity and persist atomic upserts"
layer: "infra"
deps: ["T1"]
blocks: ["T3","T9"]
acs: ["AC-07","AC-08","AC-09","AC-13","AC-17"]
files_hint: ["backend/app/channels/models.py","backend/app/channels/repository.py","backend/migrations/env.py","backend/tests/test_channel_repository.py"]
owner: "Backend Lead"
estimate: "7h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T2 — Map the channel-link entity and persist atomic upserts

## Place in the sequence

- **Blocked by:** T1 — Promote and verify the channel-link Alembic migration.
- **Blocks:** T3 — Implement identity-bound conditional unlink, T9 — Revalidate selected identity and commit channel association.
- **Wave:** 2.
- **Lane:** Shared files with T3; serialize edits to overlapping files and follow the dependency order.

## Why (user story)

> **As a** Broadcaster
> **I want** to explicitly confirm the resolved FACEIT profile
> **So that** my Twitch channel has a saved player association for future match tracking.
— `spec.md §4, US-02, verbatim` · full text: [spec.md](../spec.md)

> **As a** Broadcaster
> **I want** to see the current link state whenever I return to the configuration view
> **So that** I can tell which profile is associated with my channel and understand its testing prerequisites.
— `spec.md §4, US-03, verbatim` · full text: [spec.md](../spec.md)

The repository maps last confirmed identity and display metadata into one transactionally updated channel row.

## Inlined context

> The agreed approach is a nickname lookup with a profile preview followed by explicit confirmation. Each Twitch channel can have one saved FACEIT profile, and the same profile may be linked to multiple channels independently. A broadcaster can replace or unlink the profile later. A valid profile can be saved during testing regardless of its match-event enrollment, and the configuration presents the same general enrollment prerequisite for every linked profile.
— `spec.md §1, agreed approach, verbatim` · full text: [spec.md](../spec.md)

> repository.py                     channel-scoped reads and atomic writes
> models.py                         Channel link mapping
— `sad.md §5, module responsibilities, abridged` · full text: [sad.md](../sad.md)

> | Association integrity | 100% of successful saves survive service restart, with one effective link per channel | Persistence, duplicate confirmation, concurrent selection and restart tests |
— `spec.md §6, Association integrity, verbatim` · full text: [spec.md](../spec.md)

> | Persistence and concurrency | Channel ID as unique key, no uniqueness on FACEIT Player ID. Atomic upsert, conditional unlink by channel and confirmed Player ID, current read after stale operation. Last successful commit determines current state. Use application session factory with a short transaction per write. | ADR 0002 |
— `sad.md §8, Persistence and concurrency, verbatim` · full text: [sad.md](../sad.md)

> S->>D: Atomically upsert channel link by verified channel ID
> Note over S,D: persists one Channel link with selected Player ID and last confirmed public metadata
> alt Commit confirmed
— `sad.md §6, Flow 2 — Confirm a channel link (US-02) selected branches, abridged` · full text: [sad.md](../sad.md)

> **Chosen:** Single current row. Store the opaque Twitch channel ID, stable FACEIT Player ID and last confirmed canonical display information. Use an atomic SQLite-backed upsert keyed by channel ID and a conditional unlink keyed by channel ID and the explicitly confirmed Player ID. Read a different current association on a stale removal. Return success only after commit. A missing row represents a successfully checked unconfigured channel. A same-ID reconfirmation refreshes saved display data without creating a second link.
— `adr/0002-store-one-current-link-per-channel.md §Decision outcome, ADR 0002, verbatim` · full text: [0002-store-one-current-link-per-channel.md](../adr/0002-store-one-current-link-per-channel.md)

> **Chosen:** Asynchronous provider adapter. Add a lifespan-managed async HTTP client (HTTPX) under the existing FACEIT integration boundary. Wrap the complete awaited verification request, response consumption and validation in an overall ten-second deadline, with appropriately bounded transport timeouts, bounded response size and no automatic provider retries. Use the Data API exact nickname lookup and lookup by Player ID. Validate response identity, public link and CS2 game information, distinguishing confirmed absence, rejected nickname, temporary errors and throttling. Execute short SQLite repository calls in a worker thread with sessions created and closed there, after verification. The detailed dependency pin and adapter interfaces follow during implementation planning.
— `adr/0004-bound-asynchronous-faceit-verification.md §Decision outcome, ADR 0004, verbatim` · full text: [0004-bound-asynchronous-faceit-verification.md](../adr/0004-bound-asynchronous-faceit-verification.md)

**Fallback:** if a slice is insufficient or contradicts the code, read its full named artifact and follow it. The upstream artifact is authoritative.

## Data delta

| Column | Type | Constraints | Change |
|---|---|---|---|
| `twitch_channel_id` | TEXT | PRIMARY KEY, NOT NULL | mapped, read/upsert |
| `faceit_player_id` | TEXT | NOT NULL | mapped, read/upsert |
| `faceit_nickname` | TEXT | NOT NULL | mapped, read/upsert |
| `faceit_profile_url` | TEXT | NOT NULL | mapped, read/upsert |
— `data-model.md §Entities, channel_links table, abridged` · full text: [data-model.md](../data-model.md)

> | Primary key index (automatically managed by SQLite) | `twitch_channel_id` | Flow 3 read/reconciliation, Flows 2 and 4 channel-keyed upsert, Flows 5 and 6 conditional delete and current-row read; AC-07–AC-09, AC-10b, AC-13–AC-14b, AC-17. |
> A channel-key lookup already identifies at most one row, so the expected Player ID predicate in unlink is applied to that record. The detailed flows contain no current query by FACEIT Player ID alone. No additional index or FK index is required for this increment. Reassess indexes when the match feature defines its own access patterns.
— `data-model.md §Indexes, channel-key access, verbatim` · full text: [data-model.md](../data-model.md)

No additional schema changes.

## API contract

Internal — no API surface.

## Acceptance criteria

### AC-07 — domain invariant

> **Given** a channel already links to the selected FACEIT Player ID
> **When** the Broadcaster confirms that same profile again
> **Then** the channel retains exactly one effective association, refreshes its saved profile display information using the successful confirmation, and confirms the operation without creating a duplicate.
— `spec.md §5, AC-07, verbatim` · full text: [spec.md](../spec.md)

### AC-08 — happy

> **Given** a Broadcaster has successfully saved a channel link
> **When** the Broadcaster returns on another configuration session or after a service restart
> **Then** the configuration displays the saved profile association and the general testing prerequisite for live match tracking.
— `spec.md §5, AC-08, verbatim` · full text: [spec.md](../spec.md)

### AC-09 — domain invariant

> **Given** a saved FACEIT profile later changes its nickname
> **When** the saved association is used or reopened
> **Then** it still identifies the same FACEIT Player ID, and the configuration displays the last confirmed nickname until the Broadcaster successfully reconfirms that profile. A lookup or canceled selection alone leaves saved display information unchanged.
— `spec.md §5, AC-09, verbatim` · full text: [spec.md](../spec.md)

### AC-13 — domain invariant

> **Given** a Broadcaster configures the same channel from two sessions
> **When** both sessions successfully confirm different eligible profiles concurrently
> **Then** the channel retains exactly one complete link, and reopening configuration displays the association from the successful save recorded last.
— `spec.md §5, AC-13, verbatim` · full text: [spec.md](../spec.md)

### AC-17 — domain invariant

> **Given** two authorized Broadcasters independently link the same FACEIT Player ID to their respective channels
> **When** one Broadcaster replaces or unlinks their profile
> **Then** the other channel's association remains intact.
— `spec.md §5, AC-17, verbatim` · full text: [spec.md](../spec.md)

## Checklist

- [ ] Add the Channel link SQLAlchemy mapping to the shared Base and make it discoverable in Alembic metadata; match T1's staged schema.
- [ ] Implement short-lived session-factory read by verified channel ID and atomic SQLite conflict-target upsert replacing all profile fields together. Create and close each session in the repository operation's owning thread.
- [ ] Exercise read/absence, same-ID metadata refresh, successful replacement, restart/reopen and concurrent committed upserts with real temporary SQLite. Verify separate channels can share a Player ID.

## Edge cases

| Case | Behaviour |
|---|---|
| Same Player ID reconfirmed | One current row with refreshed nickname and URL. |
| Two concurrent valid saves | Exactly one complete row, last successful commit wins. |
| Different channels share an identity | Rows are independent by channel ID. |
| Rollback or write failure | Failed action has no committed effect. |

## Definition of Done

- [ ] Repository integration tests pass for mapped schema, atomic upsert, same-ID refresh, last-commit-wins, restart recovery and channel isolation.
- [ ] Focused tests introduced for the behavior in this task pass through normal entry points or the relevant unit boundary.
- [ ] All inlined hard rules continue to hold.
- [ ] Applicable project build, lint and test gates are green.
