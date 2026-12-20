---
id: T3
title: "Implement identity-bound conditional unlink"
layer: "infra"
deps: ["T2"]
blocks: ["T10"]
acs: ["AC-14","AC-14b","AC-15","AC-17"]
files_hint: ["backend/app/channels/repository.py","backend/tests/test_channel_repository.py"]
owner: "Backend Lead"
estimate: "4h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T3 — Implement identity-bound conditional unlink

## Place in the sequence

- **Blocked by:** T2 — Map the channel-link entity and persist atomic upserts.
- **Blocks:** T10 — Expose channel-scoped read and conditional unlink use cases.
- **Wave:** 3.
- **Lane:** Shared files with T2; serialize edits to overlapping files and follow the dependency order.

## Why (user story)

> **As a** Broadcaster
> **I want** to remove the saved link from my channel
> **So that** the channel stops being associated with that player until I configure another profile.
— `spec.md §4, US-05, verbatim` · full text: [spec.md](../spec.md)

Conditional removal protects a newer identity from an obsolete confirmation and leaves other channel records independent.

## Inlined context

> The agreed approach is a nickname lookup with a profile preview followed by explicit confirmation. Each Twitch channel can have one saved FACEIT profile, and the same profile may be linked to multiple channels independently. A broadcaster can replace or unlink the profile later. A valid profile can be saved during testing regardless of its match-event enrollment, and the configuration presents the same general enrollment prerequisite for every linked profile.
— `spec.md §1, agreed approach, verbatim` · full text: [spec.md](../spec.md)

> repository.py                     channel-scoped reads and atomic writes
— `sad.md §5, module responsibilities, abridged` · full text: [sad.md](../sad.md)

> | Failure preservation | 100% of confirmed failed or canceled replacements and unlinks leave the saved association unchanged by the unsuccessful action | Exercise lookup, save, authorization and cancellation failures, including independent successful changes from other sessions and state reconciliation after an unknown response |
— `spec.md §6, Failure preservation, verbatim` · full text: [spec.md](../spec.md)

> S->>D: Conditionally delete by channel ID and confirmed Player ID
> S->>D: Read current association by channel ID in same transaction
> alt Current profile differs
> else Channel already unconfigured
> else Confirmed transaction failure
— `sad.md §6, Flow 5 — Unlink a FACEIT profile (US-05) selected branches, abridged` · full text: [sad.md](../sad.md)

> **Chosen:** Single current row. Store the opaque Twitch channel ID, stable FACEIT Player ID and last confirmed canonical display information. Use an atomic SQLite-backed upsert keyed by channel ID and a conditional unlink keyed by channel ID and the explicitly confirmed Player ID. Read a different current association on a stale removal. Return success only after commit. A missing row represents a successfully checked unconfigured channel. A same-ID reconfirmation refreshes saved display data without creating a second link.
— `adr/0002-store-one-current-link-per-channel.md §Decision outcome, ADR 0002, verbatim` · full text: [0002-store-one-current-link-per-channel.md](../adr/0002-store-one-current-link-per-channel.md)

**Fallback:** if a slice is insufficient or contradicts the code, read its full named artifact and follow it. The upstream artifact is authoritative.

## Data delta

| Column | Type | Constraints | Change |
|---|---|---|---|
| `twitch_channel_id` | TEXT | PRIMARY KEY, NOT NULL | existing table, scoped operation |
| `faceit_player_id` | TEXT | NOT NULL | existing table, scoped operation |
| `faceit_nickname` | TEXT | NOT NULL | existing table, scoped operation |
| `faceit_profile_url` | TEXT | NOT NULL | existing table, scoped operation |
— `data-model.md §Entities, channel_links table, abridged` · full text: [data-model.md](../data-model.md)

> | Primary key index (automatically managed by SQLite) | `twitch_channel_id` | Flow 3 read/reconciliation, Flows 2 and 4 channel-keyed upsert, Flows 5 and 6 conditional delete and current-row read; AC-07–AC-09, AC-10b, AC-13–AC-14b, AC-17. |
> A channel-key lookup already identifies at most one row, so the expected Player ID predicate in unlink is applied to that record. The detailed flows contain no current query by FACEIT Player ID alone. No additional index or FK index is required for this increment. Reassess indexes when the match feature defines its own access patterns.
— `data-model.md §Indexes, channel-key access, verbatim` · full text: [data-model.md](../data-model.md)

No additional schema changes.

## API contract

Internal — no API surface.

## Acceptance criteria

### AC-14 — happy

> **Given** a Broadcaster has a saved channel link
> **When** the Broadcaster confirms that the profile should be unlinked
> **Then** the channel becomes unconfigured, subsequent match lookups have no selected profile, and the unconfigured state persists after restart.
— `spec.md §5, AC-14, verbatim` · full text: [spec.md](../spec.md)

### AC-14b — domain invariant

> **Given** a Broadcaster is confirming removal of a specific linked FACEIT Player ID and another configuration session has since saved a different profile for the channel
> **When** the Broadcaster confirms the removal of the former profile
> **Then** the newer association remains effective, the current profile is displayed, and removal requires a new confirmation for that profile.
— `spec.md §5, AC-14b, verbatim` · full text: [spec.md](../spec.md)

### AC-15 — error

> **Given** a Broadcaster has a saved channel link
> **When** the Broadcaster cancels the unlink action or the operation is confirmed to have failed
> **Then** the canceled or unsuccessful action leaves the saved association intact, with a clear retry option for a confirmed failure that is not a stale removal. Independent successful changes from other sessions remain effective.
— `spec.md §5, AC-15, verbatim` · full text: [spec.md](../spec.md)

### AC-17 — domain invariant

> **Given** two authorized Broadcasters independently link the same FACEIT Player ID to their respective channels
> **When** one Broadcaster replaces or unlinks their profile
> **Then** the other channel's association remains intact.
— `spec.md §5, AC-17, verbatim` · full text: [spec.md](../spec.md)

## Checklist

- [ ] Implement conditional delete by verified channel ID and expected Player ID in the same repository module. Read current state within the transaction if no row was deleted.
- [ ] Return distinct committed absence, stale current-link result and confirmed storage failure. Report success only after commit.
- [ ] Extend repository tests for same-ID unlink, already absent, stale A when B is current, transaction failure, persistence across reopen and independent other-channel row.

## Edge cases

| Case | Behaviour |
|---|---|
| Stale unlink for profile A after B committed | Preserve B and return B's current association. |
| Already unconfigured | Return confirmed absence as a no-op. |
| Other channel has the same player | Delete scopes exclusively to verified channel. |

## Definition of Done

- [ ] Real SQLite tests pass for conditional unlink, stale protection, already-absent result, confirmed failure and independent-channel preservation.
- [ ] Focused tests introduced for the behavior in this task pass through normal entry points or the relevant unit boundary.
- [ ] All inlined hard rules continue to hold.
- [ ] Applicable project build, lint and test gates are green.
