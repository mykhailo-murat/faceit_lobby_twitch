---
id: "T6"
title: "Atomically persist event receipt, candidate work and terminal disposition"
layer: "infra"
deps: ["T2", "T5"]
blocks: ["T9", "T10", "T11", "T12"]
acs: ["AC-01", "AC-01b", "AC-06", "AC-07", "AC-10"]
files_hint: ["backend/app/matches/intake_repository.py", "backend/tests/test_match_intake_repository.py"]
owner: "Backend Lead"
estimate: "7h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T6 — Atomically persist event receipt, candidate work and terminal disposition

## Place in the sequence

- **Blocked by:** T2 — Map canonical match, selection and durable work ORM entities, T5 — Validate and normalize FACEIT lifecycle notification identity.
- **Blocks:** T9 — Commit eligible roster, player precedence and failure state atomically, T10 — Wire lifespan scheduler and independently configured match capabilities, T11 — Resolve current channel roster in one authorized consistent snapshot, T12 — Serve authenticated FACEIT webhook intake contract.
- **Wave:** 3 (dependency depth, shared-file lanes serialize overlapping changes).
- **Lane:** Own lane. No shared planned files with other tasks..

## Why (user story)

> **As a** Broadcaster
>
> **I want** the extension to follow the FACEIT profile linked to my Twitch channel automatically when I play a new match
>
> **So that** my viewers get the correct roster without manual match entry.
— `spec.md §4, US-01, verbatim` · full text: [spec.md](../spec.md)

> **As a** Viewer
>
> **I want** the roster overlay to reflect match completion or cancellation
>
> **So that** I do not mistake players from a previous match for live participants.
— `spec.md §4, US-05, verbatim` · full text: [spec.md](../spec.md)

> **As a** Viewer
>
> **I want** the overlay to present confirmed match data associated with the Twitch channel I am watching
>
> **So that** other channels, incomplete rosters and untrusted notifications cannot mislead me.
— `spec.md §4, US-07, verbatim` · full text: [spec.md](../spec.md)

Accept known lifecycle notifications durably and make terminal and duplicate events safe even when a verification is outstanding.

## Inlined context

> The approach is to discover matches automatically from verified FACEIT match lifecycle notifications, associate a confirmed match with the channel link by FACEIT Player ID, and make the two complete teams accessible in the Twitch player from game start until match completion or cancellation. The desktop view contains a left and a right team icon. Hovering an icon reveals its team panel from the corresponding edge. The mobile Twitch extension view offers two team selectors that reveal the five corresponding players on tap. Viewers share the match data for a channel and interact independently on either surface.
— `spec.md §1, committed approach, abridged` · full text: [spec.md](../spec.md)

> models.py / repository.py         Planned canonical match, player selection, event receipt and work persistence
— `sad.md §5, module boundary and collaborators, abridged` · full text: [sad.md](../sad.md)

> | Roster accuracy and isolation | 100% of the planned acceptance cases satisfy roster eligibility, channel isolation and terminal-state invariants | Assert two groups of five distinct player identities, FACEIT team order, linked-player highlight, correct channel, and no resurrection of ended matches |
> | Terminal and link-change visibility | p95 ≤ 10 s after the terminal outcome or link change has been accepted | Compare accepted transitions with removal of desktop icons and mobile selectors and closure of open lists in existing viewer sessions during paced lifecycle cases |
— `spec.md §6, relevant measured quality targets, abridged` · full text: [spec.md](../spec.md)

> - **AuthZ/AuthN impact** — Read current roster state only in the authenticated Twitch channel context of the viewer or broadcaster. Accept match lifecycle notifications only from the configured authenticated FACEIT event source. Existing owner-only channel-link permissions continue to govern configuration.
>   - Cross-channel read or mutation — deny attempts outside the authorized channel or role.
>   - Forged, malformed or replayed notifications — reject unauthenticated or malformed notifications and make repeated or outdated legitimate notifications harmless.
— `spec.md §6.1, authentication, authorization and credential constraints, abridged` · full text: [spec.md](../spec.md)

> S->>D: Check normalized event identity and match lifecycle state
> S->>D: Atomically record receipt and coalesce due work
> alt Commit succeeds
> else Failed or unknown commit
> opt Later genuinely relevant lifecycle notification after exhaustion
— `sad.md §6, US-01 — Discover and verify a known match, abridged` · full text: [sad.md](../sad.md)

> S->>D: Atomically record receipt, terminal tombstone and cancel due work
> opt Late or duplicate notification for older match
> S->>D: Check event identity and terminal disposition
— `sad.md §6, US-05 — Apply terminal outcomes and newer-match precedence, abridged` · full text: [sad.md](../sad.md)

> Transactionally persist normalized accepted notification and create/coalesce durable verification work keyed by match ID before acknowledging. For authenticated terminal types `match_status_finished`, `match_status_cancelled` and `match_status_aborted`, atomically mark that match terminal and invalidate active visibility and pending verification before success. A terminal notification alone suffices for that match. A nonterminal notification never overrides terminal state. Store only fields necessary for event identity, lifecycle, timing and work; avoid storing raw webhook bodies or credentials. Acknowledge committed duplicates; on failed/unknown commit return a retriable failure, since a repeated delivery cannot corrupt state. Do not assume FACEIT will retry after any particular response.
— `adr/0003-persist-notifications-before-acknowledging-delivery.md §Decision outcome, ADR 0003, abridged` · full text: [0003-persist-notifications-before-acknowledging-delivery.md](../adr/0003-persist-notifications-before-acknowledging-delivery.md)

> Set player selection from eligible matches by reliable gameplay start, never event receipt time. A newer confirmed match advances that player's high-water even if the previous match has not ended. Equal/unknown start ordering does not replace a still-eligible existing selection. Preserve the high-water after terminal outcome, removal or invalidity so an older match cannot be restored. A match-wide terminal outcome disqualifies it for every player, but supersession is player-specific. A valid later verification may recover the same selected match after temporary failure or structural invalidation, provided it is still the latest selection and nonterminal. A successful newer contradictory membership result invalidates the affected player's roster selection without erasing high-water; a structurally invalid match invalidates visibility for all affected participants. A match details identity mismatch is not trusted as evidence of membership.
— `adr/0004-store-canonical-match-and-player-selection-state.md §Decision outcome, ADR 0004, abridged` · full text: [0004-store-canonical-match-and-player-selection-state.md](../adr/0004-store-canonical-match-and-player-selection-state.md)

> | Callback overload or provider delivery loss | High | Reject malformed/unauthenticated before state changes, enforce local admission limits, record every overload rejection and measure pre-enrolled event traffic. No provider retry guarantee; verify wider recovery in step 6 before release. | Tech Lead |
> | Single-worker SQLite contention or overdue due work | Medium | Short transactions, bounded claim work, durable file and migration/backup exercises. Monitor SQLite busy and due-work lag. Multiple replicas require a shared claim and quota topology and a database capacity decision before scale. | Tech Lead |
— `sad.md §11, risk/mitigation hard rules, abridged` · full text: [sad.md](../sad.md)

**Fallback:** If an inlined slice is insufficient, ambiguous or contradicts the current code, read the full named artifact. The upstream text and verified repository behavior are authoritative. Do not invent missing requirements.

## Data delta

No DB changes. The following persisted fields are the input/output mapping or state touched by this task.

| Entity | Columns (type, constraint) |
|---|---|
| `matches` | `faceit_match_id` TEXT (PK, NOT NULL); `lifecycle_state` TEXT (NOT NULL); `gameplay_started_at` INTEGER (nullable); `roster_valid` INTEGER (NOT NULL); `last_eligible_verified_at_ms` INTEGER (nullable); `first_failure_at_ms` INTEGER (nullable); `terminal_observed_at_ms` INTEGER (nullable); `requires_recheck` INTEGER (NOT NULL) |
| `match_event_receipts` | `event_key` TEXT (PK, NOT NULL); `faceit_match_id` TEXT (NOT NULL, FK → `matches(faceit_match_id)`); `event_type` TEXT (NOT NULL); `source_event_id` TEXT (nullable); `source_timestamp_ms` INTEGER (nullable); `received_at_ms` INTEGER (NOT NULL) |
| `match_verification_work` | `faceit_match_id` TEXT (PK, NOT NULL, FK → `matches(faceit_match_id)`); `work_state` TEXT (NOT NULL); `generation` INTEGER (NOT NULL); `claimed_generation` INTEGER (nullable); `observation_started_at_ms` INTEGER (nullable); `next_due_at_ms` INTEGER (nullable); `consecutive_failures` INTEGER (NOT NULL); `last_outcome` TEXT (NOT NULL) |
| `match_candidate_players` | `faceit_match_id` TEXT (PK part, NOT NULL, FK → `matches(faceit_match_id)`); `faceit_player_id` TEXT (PK part, NOT NULL) |
— `data-model.md §Entities, matches, match_event_receipts, match_verification_work, match_candidate_players, abridged` · full text: [data-model.md](../data-model.md)

> | `match_event_receipts` PK | `event_key` | US-01/05/07 deterministic deduplication and retry after ambiguous commit. |
> | `ix_match_event_receipts_match_source_time` | `faceit_match_id, source_timestamp_ms` | US-01/05 check prior source timestamp for distinct later event and scan receipts of the identified match; FK index. |
> | `match_verification_work` PK | `faceit_match_id` | US-01/05/07 coalesce per match, lookup claim, conditionally complete, fence or stop; match FK. |
> | `ix_match_verification_work_due` | `work_state, claimed_generation, next_due_at_ms, faceit_match_id` | US-01/07 select unclaimed scheduled work due by current time in deterministic order. |
> | `match_candidate_players` PK | `faceit_match_id, faceit_player_id` | US-01/07 unique hints, clear/reconcile all hints for a match; match FK. |
— `data-model.md §Indexes, matching query/index rules, abridged` · full text: [data-model.md](../data-model.md)


> **Event intake (US-01/05/07, AC-01b, AC-06/07/10).** Validate authentication, shape and source admission before touching persistence. Insert/obtain the canonical match row and insert the receipt by deterministic key with `ON CONFLICT(event_key) DO NOTHING`. If the receipt already exists, return the committed disposition without rescheduling or changing visibility. For new receipts, inspect the prior accepted event ordering, terminal state and current work together. Commit the receipt, candidate hints (when applicable) and allowed scheduling as a single unit. A terminal event records terminal outcome, clears roster validity, stops/fences work and discards hints in the same unit. Retain player selection high-water. Ack only after commit; on ambiguous commit a repeat checks the durable event key and cannot create another observation cycle or grace window.
— `data-model.md §Transaction and query semantics, Event intake, abridged` · full text: [data-model.md](../data-model.md)

## API contract

- `POST /api/v1/matches/faceit/webhook` (`receiveFaceitNotification`), independent `X-Faceit-Webhook-Token`, streamed cap 1048576 bytes.
- Required supported event keys: event, payload; payload.id opaque nonblank string 1–256 characters. Event names: match_object_created, match_status_configuring, match_status_ready, match_status_finished, match_status_cancelled, match_status_aborted. Optional metadata: event_id, timestamp, transaction_id, retry_count, version, optional participant hints in payload.teams. Additional provider fields tolerated; unsupported well-shaped event ignored.
- Normalized receipt identity (event ID or source timestamp fallback plus match/event semantics) is retained through MVP. No caller-generated Idempotency-Key header.
- Responses: `204` empty acknowledgement (Cache-Control), `503` `matches.webhook_unavailable / matches.webhook_storage_unavailable` (Cache-Control).
— `contracts/openapi.yaml §paths/components, operationId receiveFaceitNotification, abridged` · full text: [openapi.yaml](../contracts/openapi.yaml)

## Acceptance criteria

### AC-01 — happy

> **Given** a Broadcaster's Twitch channel links a pre-enrolled test player and the linked player starts a regular FACEIT CS2 match whose lifecycle notifications are delivered
>
> **When** the match is confirmed to be in gameplay with a complete match roster containing the linked FACEIT Player ID
>
> **Then** the channel's current match becomes available automatically through two desktop team icons and two team selectors in the opened mobile extension, without any match entry or additional broadcaster action.
— `spec.md §5, AC-01, verbatim` · full text: [spec.md](../spec.md)

### AC-01b — error

> **Given** a match lifecycle notification has identified a candidate match, but FACEIT still reports preparations, its verification is temporarily unavailable, or its details are incomplete
>
> **When** a subsequent verification can be attempted within the defined retry budget
>
> **Then** the extension automatically rechecks the known match until FACEIT confirms gameplay and complete eligible details, a terminal outcome is confirmed, or the defined observation window or failure retry budget is exhausted. A successful confirmation that the match is still preparing is an ordinary pre-game state, with no temporary-unavailability status. Once the match becomes eligible, the corresponding desktop team icons or mobile team selectors are available. If required information remains unavailable or incomplete after the failure retry budget is exhausted, the unconfirmed roster remains hidden and temporary unavailability is reported; a later relevant notification may trigger another verification attempt. This does not require discovery of a match whose notifications were never received.
— `spec.md §5, AC-01b, verbatim` · full text: [spec.md](../spec.md)

### AC-06 — happy

> **Given** the current match's desktop team icons or mobile team selectors are available, with a team list open or closed
>
> **When** FACEIT confirms a terminal outcome for that match, including through an authenticated, valid terminal notification identifying that match
>
> **Then** the extension clears the match, hides both desktop team icons, removes the mobile team selectors, and closes any open team panel or mobile player list for existing and newly joining viewers. A valid authenticated terminal notification for that match is sufficient for clearing it even if a subsequent details retrieval fails. Viewers no longer see nicknames from the ended match.
— `spec.md §5, AC-06, verbatim` · full text: [spec.md](../spec.md)

### AC-07 — domain invariant

> **Given** a linked profile has a confirmed terminal outcome for a previous match or a distinct confirmed current match
>
> **When** a duplicate or late match lifecycle notification for the previous match arrives
>
> **Then** the extension keeps the previous match cleared and preserves any distinct confirmed current match. An ended or superseded match cannot become current again because of an older notification.
— `spec.md §5, AC-07, verbatim` · full text: [spec.md](../spec.md)

### AC-10 — error

> **Given** a purported match lifecycle notification is malformed or its source cannot be authenticated
>
> **When** it attempts to alter a linked profile's current match
>
> **Then** the extension rejects the notification, records the reason for operational investigation and preserves the existing verified match state.
— `spec.md §5, AC-10, verbatim` · full text: [spec.md](../spec.md)

## Checklist

- [ ] Build a repository transaction that creates/loads the canonical match record, inserts normalized receipt if absent, and conditionally creates/coalesces candidate work and validated hints. Distinct relevant newer source evidence can reopen an exhausted candidate cycle, duplicates cannot.
- [ ] For valid terminal notifications atomically commit terminal tombstone and invalid roster state, fence/stop work and clear hints before success. Preserve per-player selection/high-water and any unrelated/newer selected match.
- [ ] Handle failed and unknown commit separately from accepted disposition. On safe retry check durable receipt key. Never claim success before confirmed commit. Record only sanitized disposition categories.
- [ ] Test duplicate, late, out-of-order and exhausted-cycle notifications, terminal-only record, repeat terminal, terminal during outstanding claim, rollback/unknown-commit reconciliation and durable reopen.

## Edge cases

| Case | Behaviour |
|---|---|
| Late nonterminal event after terminal | Record permitted receipt/disposition but never clear tombstone or reopen work. |
| Terminal while a provider claim exists | Increment/fence generation and invalidate roster within the intake transaction. |
| Failed or ambiguous commit | No accepted disposition; safe redelivery resolves durable state. |

## Definition of Done

- [ ] Real SQLite intake integration tests prove durable deduplication, bounded candidate reopening, immediate terminal dominance and safe rollback/unknown commit.
- [ ] Focused tests for the task's normal entry point or unit boundary are passing.
- [ ] All relevant inlined hard rules are respected.
- [ ] Applicable repository build, lint and test gates are green.
