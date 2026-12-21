---
id: "T5"
title: "Validate and normalize FACEIT lifecycle notification identity"
layer: "domain"
deps: []
blocks: ["T6", "T12"]
acs: ["AC-01", "AC-07", "AC-10"]
files_hint: ["backend/app/integrations/faceit/notifications.py", "backend/tests/test_match_notifications.py"]
owner: "Backend Lead"
estimate: "5h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T5 — Validate and normalize FACEIT lifecycle notification identity

## Place in the sequence

- **Blocked by:** —.
- **Blocks:** T6 — Atomically persist event receipt, candidate work and terminal disposition, T12 — Serve authenticated FACEIT webhook intake contract.
- **Wave:** 1 (dependency depth, shared-file lanes serialize overlapping changes).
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

Derive minimal replay-safe event identity and optional participant hints from an authenticated bounded body before durable intake.

## Inlined context

> The approach is to discover matches automatically from verified FACEIT match lifecycle notifications, associate a confirmed match with the channel link by FACEIT Player ID, and make the two complete teams accessible in the Twitch player from game start until match completion or cancellation. The desktop view contains a left and a right team icon. Hovering an icon reveals its team panel from the corresponding edge. The mobile Twitch extension view offers two team selectors that reveal the five corresponding players on tap. Viewers share the match data for a channel and interact independently on either surface.
— `spec.md §1, committed approach, abridged` · full text: [spec.md](../spec.md)

> app/matches/                        Router plus match intake, eligibility/selection service, read model and due work
> app/integrations/faceit/client.py    Reuse bounded HTTP transport; add typed match-detail verification path
— `sad.md §5, module boundary and collaborators, abridged` · full text: [sad.md](../sad.md)

> | Roster accuracy and isolation | 100% of the planned acceptance cases satisfy roster eligibility, channel isolation and terminal-state invariants | Assert two groups of five distinct player identities, FACEIT team order, linked-player highlight, correct channel, and no resurrection of ended matches |
— `spec.md §6, relevant measured quality targets, abridged` · full text: [spec.md](../spec.md)

> - **AuthZ/AuthN impact** — Read current roster state only in the authenticated Twitch channel context of the viewer or broadcaster. Accept match lifecycle notifications only from the configured authenticated FACEIT event source. Existing owner-only channel-link permissions continue to govern configuration.
>   - Cross-channel read or mutation — deny attempts outside the authorized channel or role.
>   - Forged, malformed or replayed notifications — reject unauthenticated or malformed notifications and make repeated or outdated legitimate notifications harmless.
— `spec.md §6.1, authentication, authorization and credential constraints, abridged` · full text: [spec.md](../spec.md)

> alt Invalid, unsupported or over quota
> S->>D: Check normalized event identity and match lifecycle state
> alt Duplicate or terminal match with late nonterminal event
— `sad.md §6, US-01 — Discover and verify a known match, abridged` · full text: [sad.md](../sad.md)

> S->>S: Authenticate configured source before parsing and validate bounded supported event
> alt Unauthenticated or malformed notification
> S->>D: Check normalized idempotency identity and existing terminal state
— `sad.md §6, US-07 — Reject untrusted input and invalidate contradictory rosters, abridged` · full text: [sad.md](../sad.md)

> **Chosen:** Option 1, confirmed by the project owner. Add the production authenticated FACEIT intake to `app/matches` through the existing FastAPI app. Authenticate before parsing, enforce the existing 1 MiB streaming-body precedent, validate recognized lifecycle event name and opaque bounded `payload.id`, and validate relevant envelope fields when present. The verified captures include `event_id`, `transaction_id`, `timestamp`, `retry_count` and `payload.id`; persist the minimal normalized receipt and a deduplicated identity based on available event identity plus match/event semantics. Exact duplicates do not create work or extend observation or failure deadlines. Invalid/malformed or unauthenticated requests do not mutate state.
— `adr/0003-persist-notifications-before-acknowledging-delivery.md §Decision outcome, ADR 0003, abridged` · full text: [0003-persist-notifications-before-acknowledging-delivery.md](../adr/0003-persist-notifications-before-acknowledging-delivery.md)

> **Chosen:** Option 1, confirmed by the project owner. Add the production authenticated FACEIT intake to `app/matches` through the existing FastAPI app. Authenticate before parsing, enforce the existing 1 MiB streaming-body precedent, validate recognized lifecycle event name and opaque bounded `payload.id`, and validate relevant envelope fields when present. The verified captures include `event_id`, `transaction_id`, `timestamp`, `retry_count` and `payload.id`; persist the minimal normalized receipt and a deduplicated identity based on available event identity plus match/event semantics. Exact duplicates do not create work or extend observation or failure deadlines. Invalid/malformed or unauthenticated requests do not mutate state.
— `adr/0003-persist-notifications-before-acknowledging-delivery.md §Decision outcome, ADR 0003, abridged` · full text: [0003-persist-notifications-before-acknowledging-delivery.md](../adr/0003-persist-notifications-before-acknowledging-delivery.md)

> | Callback overload or provider delivery loss | High | Reject malformed/unauthenticated before state changes, enforce local admission limits, record every overload rejection and measure pre-enrolled event traffic. No provider retry guarantee; verify wider recovery in step 6 before release. | Tech Lead |
— `sad.md §11, risk/mitigation hard rules, abridged` · full text: [sad.md](../sad.md)

**Fallback:** If an inlined slice is insufficient, ambiguous or contradicts the current code, read the full named artifact. The upstream text and verified repository behavior are authoritative. Do not invent missing requirements.

## Data delta

No DB changes. The following persisted fields are the input/output mapping or state touched by this task.

| Entity | Columns (type, constraint) |
|---|---|
| `match_event_receipts` | `event_key` TEXT (PK, NOT NULL); `faceit_match_id` TEXT (NOT NULL, FK → `matches(faceit_match_id)`); `event_type` TEXT (NOT NULL); `source_event_id` TEXT (nullable); `source_timestamp_ms` INTEGER (nullable); `received_at_ms` INTEGER (NOT NULL) |
| `match_candidate_players` | `faceit_match_id` TEXT (PK part, NOT NULL, FK → `matches(faceit_match_id)`); `faceit_player_id` TEXT (PK part, NOT NULL) |
— `data-model.md §Entities, match_event_receipts, match_candidate_players, abridged` · full text: [data-model.md](../data-model.md)

## API contract

- `POST /api/v1/matches/faceit/webhook` (`receiveFaceitNotification`), independent `X-Faceit-Webhook-Token`, streamed cap 1048576 bytes.
- Required supported event keys: event, payload; payload.id opaque nonblank string 1–256 characters. Event names: match_object_created, match_status_configuring, match_status_ready, match_status_finished, match_status_cancelled, match_status_aborted. Optional metadata: event_id, timestamp, transaction_id, retry_count, version, optional participant hints in payload.teams. Additional provider fields tolerated; unsupported well-shaped event ignored.
- Normalized receipt identity (event ID or source timestamp fallback plus match/event semantics) is retained through MVP. No caller-generated Idempotency-Key header.
- Responses: `204` empty acknowledgement (Cache-Control), `400` `matches.invalid_notification_json` (Cache-Control), `401` `matches.invalid_webhook_token` (Cache-Control), `413` `matches.notification_too_large` (Cache-Control), `422` `matches.invalid_notification` (Cache-Control), `429` `matches.webhook_rate_limited` (Cache-Control, Retry-After), `503` `matches.webhook_unavailable / matches.webhook_storage_unavailable` (Cache-Control).
— `contracts/openapi.yaml §paths/components, operationId receiveFaceitNotification, abridged` · full text: [openapi.yaml](../contracts/openapi.yaml)

## Acceptance criteria

### AC-01 — happy

> **Given** a Broadcaster's Twitch channel links a pre-enrolled test player and the linked player starts a regular FACEIT CS2 match whose lifecycle notifications are delivered
>
> **When** the match is confirmed to be in gameplay with a complete match roster containing the linked FACEIT Player ID
>
> **Then** the channel's current match becomes available automatically through two desktop team icons and two team selectors in the opened mobile extension, without any match entry or additional broadcaster action.
— `spec.md §5, AC-01, verbatim` · full text: [spec.md](../spec.md)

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

- [ ] Implement a pure normalizer for already authenticated, size-bounded JSON objects. Admit only recognized lifecycle event names to state mutation, classify well-shaped unsupported names as ignored, and validate bounded opaque payload.id plus supplied relevant metadata.
- [ ] Canonicalize receipt key using match/event and source event_id when present, else trustworthy timestamp, else conservative stable match/type fallback. Disregard retry_count and arrival time for dedup. Do not rely on transaction_id without evidence.
- [ ] Extract best-effort validated participant IDs only from usable optional teams/roster hints. Invalid or absent hint content cannot block an otherwise valid identified terminal event and cannot form complete roster data.
- [ ] Add fixtures for creation without teams, ready, finish/cancel/abort, ignored event, malformed known payload, timestamps, distinct and duplicate IDs, timestamp fallback, retry counter and optional hint shapes.

## Edge cases

| Case | Behaviour |
|---|---|
| Same accepted event with changed retry_count | Same deterministic normalized receipt key. |
| Missing optional event ID and timestamp | Stable conservative fallback identity, no false later advancement. |
| Terminal event with no or unusable teams | Still valid when required event and match identity are valid. |

## Definition of Done

- [ ] Pure notification tests prove supported/ignored/malformed distinction, deterministic replay-safe identity, optional metadata validation and safe hint extraction.
- [ ] Focused tests for the task's normal entry point or unit boundary are passing.
- [ ] All relevant inlined hard rules are respected.
- [ ] Applicable repository build, lint and test gates are green.
