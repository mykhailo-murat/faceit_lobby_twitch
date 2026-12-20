---
id: T10
title: "Expose channel-scoped read and conditional unlink use cases"
layer: "app"
deps: ["T3","T9"]
blocks: ["T11"]
acs: ["AC-08","AC-09","AC-10","AC-14","AC-14b","AC-15"]
files_hint: ["backend/app/channels/service.py","backend/tests/test_channel_service.py"]
owner: "Backend Lead"
estimate: "4h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T10 — Expose channel-scoped read and conditional unlink use cases

## Place in the sequence

- **Blocked by:** T3 — Implement identity-bound conditional unlink, T9 — Revalidate selected identity and commit channel association.
- **Blocks:** T11 — Wire channel configuration resources and protected service settings.
- **Wave:** 5.
- **Lane:** Shared files with T8, T9; serialize edits to overlapping files and follow the dependency order.

## Why (user story)

> **As a** Broadcaster
> **I want** to see the current link state whenever I return to the configuration view
> **So that** I can tell which profile is associated with my channel and understand its testing prerequisites.
— `spec.md §4, US-03, verbatim` · full text: [spec.md](../spec.md)

> **As a** Broadcaster
> **I want** to remove the saved link from my channel
> **So that** the channel stops being associated with that player until I configure another profile.
— `spec.md §4, US-05, verbatim` · full text: [spec.md](../spec.md)

The read and unlink use cases report authoritative committed state and protect a newer selected identity.

## Inlined context

> The agreed approach is a nickname lookup with a profile preview followed by explicit confirmation. Each Twitch channel can have one saved FACEIT profile, and the same profile may be linked to multiple channels independently. A broadcaster can replace or unlink the profile later. A valid profile can be saved during testing regardless of its match-event enrollment, and the configuration presents the same general enrollment prerequisite for every linked profile.
— `spec.md §1, agreed approach, verbatim` · full text: [spec.md](../spec.md)

> service.py                        selection, verification and mutation orchestration
— `sad.md §5, module responsibilities, abridged` · full text: [sad.md](../sad.md)

> | Configuration load and save latency | p95 ≤ 500 ms per operation, excluding the external FACEIT verification interval | Measure load, save, replacement and unlink separately during the ten-channel concurrent test |
— `spec.md §6, Configuration load and save latency, verbatim` · full text: [spec.md](../spec.md)

> S->>D: Read current association by verified channel ID
> alt Link record exists
> else Confirmed absence
> else Storage read fails
— `sad.md §6, Flow 3 — Load and reconcile saved configuration (US-03) selected branches, abridged` · full text: [sad.md](../sad.md)

> S->>D: Conditionally delete by channel ID and confirmed Player ID
> alt Current profile differs
> else Channel already unconfigured
> else Confirmed transaction failure
— `sad.md §6, Flow 5 — Unlink a FACEIT profile (US-05) selected branches, abridged` · full text: [sad.md](../sad.md)

> **Chosen:** Single current row. Store the opaque Twitch channel ID, stable FACEIT Player ID and last confirmed canonical display information. Use an atomic SQLite-backed upsert keyed by channel ID and a conditional unlink keyed by channel ID and the explicitly confirmed Player ID. Read a different current association on a stale removal. Return success only after commit. A missing row represents a successfully checked unconfigured channel. A same-ID reconfirmation refreshes saved display data without creating a second link.
— `adr/0002-store-one-current-link-per-channel.md §Decision outcome, ADR 0002, verbatim` · full text: [0002-store-one-current-link-per-channel.md](../adr/0002-store-one-current-link-per-channel.md)

> **Chosen:** Asynchronous provider adapter. Add a lifespan-managed async HTTP client (HTTPX) under the existing FACEIT integration boundary. Wrap the complete awaited verification request, response consumption and validation in an overall ten-second deadline, with appropriately bounded transport timeouts, bounded response size and no automatic provider retries. Use the Data API exact nickname lookup and lookup by Player ID. Validate response identity, public link and CS2 game information, distinguishing confirmed absence, rejected nickname, temporary errors and throttling. Execute short SQLite repository calls in a worker thread with sessions created and closed there, after verification. The detailed dependency pin and adapter interfaces follow during implementation planning.
— `adr/0004-bound-asynchronous-faceit-verification.md §Decision outcome, ADR 0004, verbatim` · full text: [0004-bound-asynchronous-faceit-verification.md](../adr/0004-bound-asynchronous-faceit-verification.md)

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

- `GET /api/v1/channels/{channel_id}/faceit-link` → 200 LinkState. Request: path `channel_id`; BearerAuth.
- Response: `LinkState`: `link` is `ChannelLink` (`twitch_channel_id`, `faceit_player_id`, `faceit_nickname`, `faceit_profile_url`) or null (confirmed absence).
- Errors: 401 channel_links.invalid_token · 403 channel_links.access_denied · 500 channel_links.storage_read_failed.
— `contracts/openapi.yaml §paths, operationId getChannelLink, abridged` · full text: [openapi.yaml](../contracts/openapi.yaml)

- `DELETE /api/v1/channels/{channel_id}/faceit-link` → 200 UnconfiguredState. Request: path `channel_id`; BearerAuth; query `expected_player_id`.
- Response: `UnconfiguredState`: `link: null`; 409 `detail.details.current_link` includes all four `ChannelLink` fields.
- Errors: 401 channel_links.invalid_token · 403 channel_links.access_denied · 409 channel_links.stale_unlink · 422 channel_links.invalid_request · 500 channel_links.storage_write_failed.
— `contracts/openapi.yaml §paths, operationId unlinkChannelLink, abridged` · full text: [openapi.yaml](../contracts/openapi.yaml)

Shared responses use `Cache-Control: no-store`. Error shape: `{detail:{code,message,details?}}`; 401 Bearer challenge; 429 Retry-After as defined. No automatic mutation retries.
— `contracts/openapi.yaml §components, BearerAuth, Error and response headers, abridged` · full text: [openapi.yaml](../contracts/openapi.yaml)

## Acceptance criteria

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

### AC-10 — error

> **Given** a Broadcaster opens the configuration
> **When** the system cannot load the current channel link state
> **Then** the configuration explains that loading failed and provides a way to retry. It reserves the unconfigured state for a channel whose association has been successfully checked.
— `spec.md §5, AC-10, verbatim` · full text: [spec.md](../spec.md)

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

## Checklist

- [ ] Add authorized-scope read and conditional unlink methods to the existing channels service. Offload sync repository work using the app's session factory as in T9.
- [ ] Distinguish current link, confirmed absence, stale unlink with current profile, load failure and known write failure. Keep provider access out of reads and unlink.
- [ ] Test service outcomes and separate local operation durations for load/unlink. A successful state check is a snapshot only, and no ambiguous operation is repeated.

## Edge cases

| Case | Behaviour |
|---|---|
| Read failure | Return load failure rather than unconfigured. |
| Unlink stale confirmation | Return current committed profile for fresh confirmation. |
| Already absent | Confirm unconfigured without provider call. |
| Confirmed unlink failure | No mutation of its own; independent changes remain effective. |

## Definition of Done

- [ ] Read/unlink service tests pass for saved/missing/error states, committed deletion, stale conflict, and no FACEIT access.
- [ ] Focused tests introduced for the behavior in this task pass through normal entry points or the relevant unit boundary.
- [ ] All inlined hard rules continue to hold.
- [ ] Applicable project build, lint and test gates are green.
