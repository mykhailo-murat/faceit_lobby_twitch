---
id: "T12"
title: "Serve authenticated FACEIT webhook intake contract"
layer: "ports"
deps: ["T5", "T6", "T10"]
blocks: ["T13", "T19"]
acs: ["AC-01", "AC-06", "AC-07", "AC-10"]
files_hint: ["backend/app/matches/routes.py", "backend/app/matches/errors.py", "backend/app/matches/__init__.py", "backend/tests/test_match_webhook_api.py"]
owner: "Backend Lead"
estimate: "6h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T12 — Serve authenticated FACEIT webhook intake contract

## Place in the sequence

- **Blocked by:** T5 — Validate and normalize FACEIT lifecycle notification identity, T6 — Atomically persist event receipt, candidate work and terminal disposition, T10 — Wire lifespan scheduler and independently configured match capabilities.
- **Blocks:** T13 — Serve the authorized roster read and publish match API schemas, T19 — Verify integrated backend match lifecycle and local load targets.
- **Wave:** 6 (dependency depth, shared-file lanes serialize overlapping changes).
- **Lane:** `backend/app/matches/routes.py` with T13; `backend/app/matches/errors.py` with T13; `backend/app/matches/__init__.py` with T10, T13.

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

Expose the versioned server-to-server callback and acknowledge only the durable supported notification disposition.

## Inlined context

> The approach is to discover matches automatically from verified FACEIT match lifecycle notifications, associate a confirmed match with the channel link by FACEIT Player ID, and make the two complete teams accessible in the Twitch player from game start until match completion or cancellation. The desktop view contains a left and a right team icon. Hovering an icon reveals its team panel from the corresponding edge. The mobile Twitch extension view offers two team selectors that reveal the five corresponding players on tap. Viewers share the match data for a channel and interact independently on either surface.
— `spec.md §1, committed approach, abridged` · full text: [spec.md](../spec.md)

> app/main.py                         Existing factory, shared resources and lifecycle-managed match loop
> routes.py                         Planned production webhook and authorized roster read boundary
— `sad.md §5, module boundary and collaborators, abridged` · full text: [sad.md](../sad.md)

> | Roster accuracy and isolation | 100% of the planned acceptance cases satisfy roster eligibility, channel isolation and terminal-state invariants | Assert two groups of five distinct player identities, FACEIT team order, linked-player highlight, correct channel, and no resurrection of ended matches |
— `spec.md §6, relevant measured quality targets, abridged` · full text: [spec.md](../spec.md)

> - **AuthZ/AuthN impact** — Read current roster state only in the authenticated Twitch channel context of the viewer or broadcaster. Accept match lifecycle notifications only from the configured authenticated FACEIT event source. Existing owner-only channel-link permissions continue to govern configuration.
>   - Cross-channel read or mutation — deny attempts outside the authorized channel or role.
>   - Forged, malformed or replayed notifications — reject unauthenticated or malformed notifications and make repeated or outdated legitimate notifications harmless.
— `spec.md §6.1, authentication, authorization and credential constraints, abridged` · full text: [spec.md](../spec.md)

> S->>S: Authenticate source, validate bounded event and admit within source quota
> alt Invalid, unsupported or over quota
> S-->>X: Acknowledge accepted event
> else Failed or unknown commit
— `sad.md §6, US-01 — Discover and verify a known match, abridged` · full text: [sad.md](../sad.md)

> S->>S: Authenticate configured source before parsing and validate bounded supported event
> alt Source over limit
> alt Durable disposition confirmed
— `sad.md §6, US-07 — Reject untrusted input and invalidate contradictory rosters, abridged` · full text: [sad.md](../sad.md)

> **Chosen:** Option 1, confirmed by the project owner. Add the production authenticated FACEIT intake to `app/matches` through the existing FastAPI app. Authenticate before parsing, enforce the existing 1 MiB streaming-body precedent, validate recognized lifecycle event name and opaque bounded `payload.id`, and validate relevant envelope fields when present. The verified captures include `event_id`, `transaction_id`, `timestamp`, `retry_count` and `payload.id`; persist the minimal normalized receipt and a deduplicated identity based on available event identity plus match/event semantics. Exact duplicates do not create work or extend observation or failure deadlines. Invalid/malformed or unauthenticated requests do not mutate state.
— `adr/0003-persist-notifications-before-acknowledging-delivery.md §Decision outcome, ADR 0003, abridged` · full text: [0003-persist-notifications-before-acknowledging-delivery.md](../adr/0003-persist-notifications-before-acknowledging-delivery.md)

> FACEIT callbacks authenticate with an independent high-entropy server-side secret provisioned through configuration and the `X-Faceit-Webhook-Token` header configured in App Studio, using constant-time comparison before parsing or storage. Fail closed if the secret is unavailable or shares another signing credential. No token in URL, client bundle or log. HTTPS/CORS exact approved Twitch origins apply to viewer requests; webhook authentication does not rely on browser CORS. Apply bounded body/input validation and minimal normalized event storage (ADR 0003). Use independent initialization for authorization, provider transport, channel proof and match webhook configuration so a missing feature-specific secret disables that capability safely without widening another. If match-provider configuration is missing, report roster unavailability and do not publish indefinitely stale data.
— `adr/0006-share-token-validation-and-separate-authorization-policies.md §Decision outcome, ADR 0006, abridged` · full text: [0006-share-token-validation-and-separate-authorization-policies.md](../adr/0006-share-token-validation-and-separate-authorization-policies.md)

> **Chosen:** Option 1, confirmed by the project owner. Implement separate in-memory rolling windows in the single process: per verified channel roster read admission of 300 per minute, and global per configured authenticated webhook source admission of 120 valid notifications per minute, including duplicates. Apply read limits after successful authentication and scope checks and before resource access; apply callback authentication, bounded body and minimum shape validation before charging the valid source. Denied reads or callback overload produce retry guidance and no protected data or state mutation. Back off viewer polls on throttling. Never acknowledge a webhook as accepted when durable receipt/terminal disposition did not commit. No undocumented guarantee of FACEIT redelivery is assumed for overloaded calls, so record admission rejection counts and investigate even one rejection during the test phase.
— `adr/0007-limit-viewer-and-webhook-traffic-separately.md §Decision outcome, ADR 0007, abridged` · full text: [0007-limit-viewer-and-webhook-traffic-separately.md](../adr/0007-limit-viewer-and-webhook-traffic-separately.md)

> | Callback overload or provider delivery loss | High | Reject malformed/unauthenticated before state changes, enforce local admission limits, record every overload rejection and measure pre-enrolled event traffic. No provider retry guarantee; verify wider recovery in step 6 before release. | Tech Lead |
> | Shared authorization refactor widens private access or emits credential material | High | Preserve owner-only route interface and tests; separate roster role policy and webhook credential, deny forged scopes/roles before access, redact logs, conduct required security review before feature acceptance. | Security Lead |
— `sad.md §11, risk/mitigation hard rules, abridged` · full text: [sad.md](../sad.md)

**Fallback:** If an inlined slice is insufficient, ambiguous or contradicts the current code, read the full named artifact. The upstream text and verified repository behavior are authoritative. Do not invent missing requirements.

## Data delta

No DB changes. The following persisted fields are the input/output mapping or state touched by this task.

| Entity | Columns (type, constraint) |
|---|---|
| `match_event_receipts` | `event_key` TEXT (PK, NOT NULL); `faceit_match_id` TEXT (NOT NULL, FK → `matches(faceit_match_id)`); `event_type` TEXT (NOT NULL); `source_event_id` TEXT (nullable); `source_timestamp_ms` INTEGER (nullable); `received_at_ms` INTEGER (NOT NULL) |
| `match_verification_work` | `faceit_match_id` TEXT (PK, NOT NULL, FK → `matches(faceit_match_id)`); `work_state` TEXT (NOT NULL); `generation` INTEGER (NOT NULL); `claimed_generation` INTEGER (nullable); `observation_started_at_ms` INTEGER (nullable); `next_due_at_ms` INTEGER (nullable); `consecutive_failures` INTEGER (NOT NULL); `last_outcome` TEXT (NOT NULL) |
| `matches` | `faceit_match_id` TEXT (PK, NOT NULL); `lifecycle_state` TEXT (NOT NULL); `gameplay_started_at` INTEGER (nullable); `roster_valid` INTEGER (NOT NULL); `last_eligible_verified_at_ms` INTEGER (nullable); `first_failure_at_ms` INTEGER (nullable); `terminal_observed_at_ms` INTEGER (nullable); `requires_recheck` INTEGER (NOT NULL) |
— `data-model.md §Entities, match_event_receipts, match_verification_work, matches, abridged` · full text: [data-model.md](../data-model.md)

> | `match_event_receipts` PK | `event_key` | US-01/05/07 deterministic deduplication and retry after ambiguous commit. |
> | `ix_match_event_receipts_match_source_time` | `faceit_match_id, source_timestamp_ms` | US-01/05 check prior source timestamp for distinct later event and scan receipts of the identified match; FK index. |
> | `match_verification_work` PK | `faceit_match_id` | US-01/05/07 coalesce per match, lookup claim, conditionally complete, fence or stop; match FK. |
> | `ix_match_verification_work_due` | `work_state, claimed_generation, next_due_at_ms, faceit_match_id` | US-01/07 select unclaimed scheduled work due by current time in deterministic order. |
— `data-model.md §Indexes, matching query/index rules, abridged` · full text: [data-model.md](../data-model.md)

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

- [ ] Mount POST /api/v1/matches/faceit/webhook under existing matches/versioned router. Authenticate configured independent header constant-time before streaming/parsing, enforce 1 MiB body and supported minimum shape. No Twitch token or raw payload accepted as auth.
- [ ] Admit valid authenticated notifications, including duplicates and ignored events, under 120 rolling-minute source quota with safe Retry-After. Ignore unsupported well-shaped event without match mutation. Use T5 normalizer and T6 offloaded durable intake.
- [ ] Return contracted 204 empty on committed/duplicate/ignored disposition; 400/401/413/422/429/503 with matches.* FastAPI detail/no-store and appropriate retry guidance. Failed/unknown commit never acknowledges. Do not assume FACEIT will redeliver. Sanitize logs and separate webhook errors from channel-owned handlers.
- [ ] Test normal HTTP entry point with signed independent test credential, missing/wrong auth before parse, missing config, malformed/oversize JSON, valid ignored, valid terminal during provider failure, duplicate, local limit, uncertain commit, no leak.

## Edge cases

| Case | Behaviour |
|---|---|
| Forged oversized or malformed request | Auth checked first, no quota or store mutation before valid source. |
| Terminal event accepted while details unavailable | 204 only after immediate terminal write. |
| Ignored non-lifecycle event | 204 empty and no persistent state mutation. |
| Quota/ambiguous write | 429 or 503, never accepted acknowledgement. |

## Definition of Done

- [ ] Webhook HTTP contract tests pass all 204 and 400/401/413/422/429/503 outcomes, durability, security order and no-store behavior.
- [ ] Focused tests for the task's normal entry point or unit boundary are passing.
- [ ] All relevant inlined hard rules are respected.
- [ ] Applicable repository build, lint and test gates are green.
