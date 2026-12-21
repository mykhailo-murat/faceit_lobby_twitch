---
id: "T19"
title: "Verify integrated backend match lifecycle and local load targets"
layer: "tests"
deps: ["T12", "T13"]
blocks: ["T20"]
acs: ["AC-01b", "AC-06", "AC-07", "AC-07b", "AC-08", "AC-09", "AC-11", "AC-12b", "AC-13"]
files_hint: ["backend/tests/test_match_acceptance.py", "backend/tests/test_match_performance.py"]
owner: "Backend Lead"
estimate: "8h"
context_budget: "L"   # justified: the integrated backend acceptance lane needs the complete cross-aggregate transition contract
status: "done"
step: "COMMIT"
---

# T19 — Verify integrated backend match lifecycle and local load targets

## Place in the sequence

- **Blocked by:** T12 — Serve authenticated FACEIT webhook intake contract, T13 — Serve the authorized roster read and publish match API schemas.
- **Blocks:** T20 — Verify end-to-end desktop/mobile journeys and document hosted evidence.
- **Wave:** 8 (dependency depth, shared-file lanes serialize overlapping changes).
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

> **As a** Broadcaster
>
> **I want** replacing or removing the channel link to prevent the old profile's matches from appearing in my channel
>
> **So that** the roster always follows my saved profile selection.
— `spec.md §4, US-06, verbatim` · full text: [spec.md](../spec.md)

> **As a** Viewer
>
> **I want** the overlay to present confirmed match data associated with the Twitch channel I am watching
>
> **So that** other channels, incomplete rosters and untrusted notifications cannot mislead me.
— `spec.md §4, US-07, verbatim` · full text: [spec.md](../spec.md)

Exercise the real migrated backend boundaries together using controlled provider responses, signed JWTs and persisted state across restart, without relying on a live provider.

## Inlined context

> The approach is to discover matches automatically from verified FACEIT match lifecycle notifications, associate a confirmed match with the channel link by FACEIT Player ID, and make the two complete teams accessible in the Twitch player from game start until match completion or cancellation. The desktop view contains a left and a right team icon. Hovering an icon reveals its team panel from the corresponding edge. The mobile Twitch extension view offers two team selectors that reveal the five corresponding players on tap. Viewers share the match data for a channel and interact independently on either surface.
— `spec.md §1, committed approach, abridged` · full text: [spec.md](../spec.md)

> app/main.py                         Existing factory, shared resources and lifecycle-managed match loop
> tests/                              Existing pytest, migrate both directions, local contract/service/integration coverage
— `sad.md §5, module boundary and collaborators, abridged` · full text: [sad.md](../sad.md)

> | Viewer-state read latency | p95 ≤ 500 ms for ten concurrent local viewer sessions once eligible match state is known | Measure channel-authorized state reads in the local concurrent acceptance exercise |
> | Concurrent viewers | ≥ 10 local viewer sessions across at least two channels, including both desktop and mobile viewer contexts and two viewers of one channel | Exercise concurrent reads and independent desktop hover, pointer exit, and mobile selection and dismissal interactions |
> | Roster accuracy and isolation | 100% of the planned acceptance cases satisfy roster eligibility, channel isolation and terminal-state invariants | Assert two groups of five distinct player identities, FACEIT team order, linked-player highlight, correct channel, and no resurrection of ended matches |
> | Temporary-failure freshness | ≤ 60 s from the first unsuccessful verification of a previously confirmed current roster during one continuous interruption | Inject successive failed verification attempts and verify that desktop and mobile roster controls and any open lists disappear by the original deadline unless an eligible confirmation arrives. Check earlier invalidation by a terminal outcome, channel-link change, superseding match or contradictory roster. |
> | Terminal and link-change visibility | p95 ≤ 10 s after the terminal outcome or link change has been accepted | Compare accepted transitions with removal of desktop icons and mobile selectors and closure of open lists in existing viewer sessions during paced lifecycle cases |
— `spec.md §6, relevant measured quality targets, abridged` · full text: [spec.md](../spec.md)

> - **AuthZ/AuthN impact** — Read current roster state only in the authenticated Twitch channel context of the viewer or broadcaster. Accept match lifecycle notifications only from the configured authenticated FACEIT event source. Existing owner-only channel-link permissions continue to govern configuration.
>   - Cross-channel read or mutation — deny attempts outside the authorized channel or role.
>   - Forged, malformed or replayed notifications — reject unauthenticated or malformed notifications and make repeated or outdated legitimate notifications harmless.
— `spec.md §6.1, authentication, authorization and credential constraints, abridged` · full text: [spec.md](../spec.md)

> S->>D: Reject obsolete completion when terminal mutation committed
> alt Strictly newer confirmed start for affected player
> V-->>U: Keep current eligible roster and existing local selection
— `sad.md §6, US-05 — Apply terminal outcomes and newer-match precedence, abridged` · full text: [sad.md](../sad.md)

> S->>D: Read channel link, player selection, canonical match, membership and freshness in one snapshot
> S-->>V: Return source-ordered teams, own linked-player highlight and freshness
— `sad.md §6, US-03/07 — Read the authorized current snapshot, abridged` · full text: [sad.md](../sad.md)

> alt Within original grace and otherwise eligible
> opt Local grace or three-second authorized-read deadline expires
> alt Same current eligible match confirmed
— `sad.md §6, US-07 — Bound temporary unavailability and recover known matches, abridged` · full text: [sad.md](../sad.md)

> Transactionally persist normalized accepted notification and create/coalesce durable verification work keyed by match ID before acknowledging. For authenticated terminal types `match_status_finished`, `match_status_cancelled` and `match_status_aborted`, atomically mark that match terminal and invalidate active visibility and pending verification before success. A terminal notification alone suffices for that match. A nonterminal notification never overrides terminal state. Store only fields necessary for event identity, lifecycle, timing and work; avoid storing raw webhook bodies or credentials. Acknowledge committed duplicates; on failed/unknown commit return a retriable failure, since a repeated delivery cannot corrupt state. Do not assume FACEIT will retry after any particular response.
— `adr/0003-persist-notifications-before-acknowledging-delivery.md §Decision outcome, ADR 0003, abridged` · full text: [0003-persist-notifications-before-acknowledging-delivery.md](../adr/0003-persist-notifications-before-acknowledging-delivery.md)

> - **Candidate preparing:** recheck every five seconds within fifteen minutes from the first accepted discovery for that observation cycle. A normal pre-game response is not temporary unavailability. A valid terminal result stops work. A genuinely later relevant notification may initiate a new bounded cycle after exhaustion; duplicate receipt does not reset the window. - **Eligible current match:** recheck every fifteen seconds while it remains potentially selected for at least one current player high-water, to detect known-match changes and transient provider loss. Confirmed terminal outcomes stop work; fully superseded matches need no active periodic verification. A previous valid selection invalidated by new contradictory details can be reverified without restoring an older selection. - **Transient or incomplete verification:** retry after five, ten and twenty seconds following consecutive failures, while the candidate observation window allows. For a candidate, exhaustion hides all unconfirmed roster data and waits for another relevant notification. For a known previously active match, continue recovery attempts no more frequently than every thirty seconds after that retry series until terminal or full supersession; successful eligible confirmation resets failure and backoff state. Repeated failures do not extend visibility. - **Grace:** transactionally record the UTC instant when the first unsuccessful verification is observed in a continuous provider interruption. The effective deadline is that instant plus the owner-approved 60 seconds. Store it once, never move it forward for subsequent failures. At expiry a read fails closed for that roster and the browser's local expiry closes any displayed list. A valid terminal, link change, newer match or contradictory roster invalidates earlier. A successful eligible verification resets the interruption, and a subsequent distinct outage starts a new interval. - **Work safety:** persist due time, attempt/observation context and a generation/claim marker. Coalesce notifications, prioritize prompt new-match/terminal handling without starving due work, and conditionally commit results only for the claimed current record. On single-worker startup, release abandoned claims and resume due records. A persisted active roster that is overdue for verification after downtime is hidden until rechecked, and restart alone does not start a new failure grace interval. Retain any stored failure deadline. Graceful shutdown stops intake scheduling, cancels outstanding I/O and leaves work recoverable after commit. A failed transaction may be safely retried under the same domain invariants.
— `adr/0005-schedule-bounded-match-verification-in-ebs.md §Decision outcome, ADR 0005, abridged` · full text: [0005-schedule-bounded-match-verification-in-ebs.md](../adr/0005-schedule-bounded-match-verification-in-ebs.md)

> Separate provider budget in ADR 0005 covers at most 30 match-verification starts per minute with one in flight, respecting upstream cooldowns. Preserve the existing channel configuration ten-checks-per-minute policy independently. Use bounded limiter memory, expire old keys/windows and avoid exposing raw identity or token values. These provisional local and hosted-test settings are configurable. Reassess before public release using real provider quota and traffic measurements. Host infrastructure can provide additional limits if required; no shared limiter service is introduced now.
— `adr/0007-limit-viewer-and-webhook-traffic-separately.md §Decision outcome, ADR 0007, abridged` · full text: [0007-limit-viewer-and-webhook-traffic-separately.md](../adr/0007-limit-viewer-and-webhook-traffic-separately.md)

> | Single-worker SQLite contention or overdue due work | Medium | Short transactions, bounded claim work, durable file and migration/backup exercises. Monitor SQLite busy and due-work lag. Multiple replicas require a shared claim and quota topology and a database capacity decision before scale. | Tech Lead |
> | Aggregate provider quota and public release traffic | Open question | Provisional local/hosted-test policy approved in ADR 0005 and ADR 0007. Confirm aggregate FACEIT request allowance including existing configuration calls, actual throttle behavior and production viewer/notification traffic before public-release verification. | Tech Lead |
> | Shared authorization refactor widens private access or emits credential material | High | Preserve owner-only route interface and tests; separate roster role policy and webhook credential, deny forged scopes/roles before access, redact logs, conduct required security review before feature acceptance. | Security Lead |
— `sad.md §11, risk/mitigation hard rules, abridged` · full text: [sad.md](../sad.md)

**Fallback:** If an inlined slice is insufficient, ambiguous or contradicts the current code, read the full named artifact. The upstream text and verified repository behavior are authoritative. Do not invent missing requirements.

## Data delta

No DB changes. The following persisted fields are the input/output mapping or state touched by this task.

| Entity | Columns (type, constraint) |
|---|---|
| `matches` | `faceit_match_id` TEXT (PK, NOT NULL); `lifecycle_state` TEXT (NOT NULL); `gameplay_started_at` INTEGER (nullable); `roster_valid` INTEGER (NOT NULL); `last_eligible_verified_at_ms` INTEGER (nullable); `first_failure_at_ms` INTEGER (nullable); `terminal_observed_at_ms` INTEGER (nullable); `requires_recheck` INTEGER (NOT NULL) |
| `player_match_selections` | `faceit_player_id` TEXT (PK, NOT NULL); `latest_faceit_match_id` TEXT (NOT NULL, FK → `matches(faceit_match_id)`); `latest_started_at` INTEGER (NOT NULL) |
| `match_event_receipts` | `event_key` TEXT (PK, NOT NULL); `faceit_match_id` TEXT (NOT NULL, FK → `matches(faceit_match_id)`); `event_type` TEXT (NOT NULL); `source_event_id` TEXT (nullable); `source_timestamp_ms` INTEGER (nullable); `received_at_ms` INTEGER (NOT NULL) |
| `match_verification_work` | `faceit_match_id` TEXT (PK, NOT NULL, FK → `matches(faceit_match_id)`); `work_state` TEXT (NOT NULL); `generation` INTEGER (NOT NULL); `claimed_generation` INTEGER (nullable); `observation_started_at_ms` INTEGER (nullable); `next_due_at_ms` INTEGER (nullable); `consecutive_failures` INTEGER (NOT NULL); `last_outcome` TEXT (NOT NULL) |
| `channel_links` | `twitch_channel_id` TEXT (PK, NOT NULL); `faceit_player_id` TEXT (NOT NULL); `faceit_nickname` TEXT (NOT NULL); `faceit_profile_url` TEXT (NOT NULL) |
— `data-model.md §Entities, matches, player_match_selections, match_event_receipts, match_verification_work, channel_links, abridged` · full text: [data-model.md](../data-model.md)

> | `ix_player_match_selections_latest_match` | `latest_faceit_match_id` | US-05/07 check whether any player still references a match for active verification and FK index. |
> | `match_event_receipts` PK | `event_key` | US-01/05/07 deterministic deduplication and retry after ambiguous commit. |
> | `ix_match_event_receipts_match_source_time` | `faceit_match_id, source_timestamp_ms` | US-01/05 check prior source timestamp for distinct later event and scan receipts of the identified match; FK index. |
> | `ix_match_verification_work_due` | `work_state, claimed_generation, next_due_at_ms, faceit_match_id` | US-01/07 select unclaimed scheduled work due by current time in deterministic order. |
— `data-model.md §Indexes, matching query/index rules, abridged` · full text: [data-model.md](../data-model.md)

## API contract

- `GET /api/v1/channels/{channel_id}/match-roster` (`getChannelRoster`). Path channel_id must equal the signed channel. JWT bearer, viewer/moderator/broadcaster in own channel. Read-only, no-store.
- `available`: roster present, grace_remaining_ms null. `temporarily_unavailable` with eligible roster: grace_remaining_ms 1–60000 integer; hidden states unconfigured, no_match, preparing, invalid_roster, temporarily_unavailable: roster null and grace null.
- Roster fields: faceit_match_id, linked_faceit_player_id, teams. Teams exactly 2 ordered positions [1, 2]; team fields team_position, team_name, players. Each has exactly 5 players, fields faceit_player_id, nickname, all ten IDs distinct and exactly one matches linked_faceit_player_id. team_name nullable.
- Responses: `200` ChannelRosterState (Cache-Control), `401` `matches.invalid_token` (Cache-Control, WWW-Authenticate), `403` `matches.access_denied` (Cache-Control), `429` `matches.roster_rate_limited` (Cache-Control, Retry-After), `500` `matches.storage_read_failed` (Cache-Control), `503` `matches.authorization_unavailable` (Cache-Control).
— `contracts/openapi.yaml §paths/components, operationId getChannelRoster, abridged` · full text: [openapi.yaml](../contracts/openapi.yaml)

- `POST /api/v1/matches/faceit/webhook` (`receiveFaceitNotification`), independent `X-Faceit-Webhook-Token`, streamed cap 1048576 bytes.
- Required supported event keys: event, payload; payload.id opaque nonblank string 1–256 characters. Event names: match_object_created, match_status_configuring, match_status_ready, match_status_finished, match_status_cancelled, match_status_aborted. Optional metadata: event_id, timestamp, transaction_id, retry_count, version, optional participant hints in payload.teams. Additional provider fields tolerated; unsupported well-shaped event ignored.
- Normalized receipt identity (event ID or source timestamp fallback plus match/event semantics) is retained through MVP. No caller-generated Idempotency-Key header.
- Responses: `204` empty acknowledgement (Cache-Control), `400` `matches.invalid_notification_json` (Cache-Control), `401` `matches.invalid_webhook_token` (Cache-Control), `413` `matches.notification_too_large` (Cache-Control), `422` `matches.invalid_notification` (Cache-Control), `429` `matches.webhook_rate_limited` (Cache-Control, Retry-After), `503` `matches.webhook_unavailable / matches.webhook_storage_unavailable` (Cache-Control).
— `contracts/openapi.yaml §paths/components, operationId receiveFaceitNotification, abridged` · full text: [openapi.yaml](../contracts/openapi.yaml)

## Acceptance criteria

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

### AC-07b — domain invariant

> **Given** a linked profile has one confirmed current match and FACEIT subsequently confirms a distinct eligible match involving that profile with a later gameplay start time
>
> **When** the newer confirmed match becomes eligible while the older match has no confirmed terminal outcome
>
> **Then** the extension replaces the older match with the newer one and clears any open desktop panel or mobile player list for the older match. Both new desktop team icons and mobile team selectors are available with their lists closed. Later notifications or verification results for the older match do not restore it or clear the newer match. When the source does not establish that a candidate is newer, the previously confirmed current match remains selected while it is eligible. A distinct candidate with an equal, earlier or indeterminate gameplay start cannot replace the player's latest confirmed match even after that prior match loses eligibility or terminates. Retain the player's latest confirmed start for subsequent comparisons. A fresh eligible confirmation of the same latest match can restore its roster while the match is nonterminal and remains the latest confirmed selection.
— `spec.md §5, AC-07b, verbatim` · full text: [spec.md](../spec.md)

### AC-08 — cross-context

> **Given** a Broadcaster's channel link refers to a profile with a current match
>
> **When** the Broadcaster replaces or unlinks the saved profile
>
> **Then** viewers of that channel stop receiving the prior profile's roster and any open desktop or mobile list showing it is cleared, including after subsequent notifications for the old profile. If the new linked profile has a known current match, its desktop team icons and mobile team selectors become available with their lists closed. Other channels linked to either profile retain their own associations.
— `spec.md §5, AC-08, verbatim` · full text: [spec.md](../spec.md)

### AC-09 — authorization

> **Given** a Viewer is authorized for one Twitch channel
>
> **When** the Viewer attempts to read roster state through a different channel identity or change a channel's match or link state
>
> **Then** the action is denied, the other channel's state is protected, and neither channel's saved state changes. Public FACEIT profile information remains independently accessible from FACEIT.
— `spec.md §5, AC-09, verbatim` · full text: [spec.md](../spec.md)

### AC-11 — domain invariant

> **Given** a discovered match has missing nicknames, duplicate player identities, incorrect team sizes, or does not contain the linked FACEIT Player ID
>
> **When** the match details are evaluated for display in the channel
>
> **Then** no desktop team icons or panels and no mobile team selectors or player lists for that match are available in that channel until the two teams and membership are confirmed. A newer trustworthy successful response that contradicts the previously confirmed roster by reporting invalid team sizes, duplicate or missing player identities, missing or empty nicknames, or absence of the linked player invalidates that roster for the affected channel immediately. This authoritative contradiction is distinct from an unsuccessful or untrusted retrieval in AC-12b. Hide its desktop and mobile roster controls and lists until eligible details are confirmed again. Viewers see no fabricated or partial player list.
— `spec.md §5, AC-11, verbatim` · full text: [spec.md](../spec.md)

### AC-12b — error

> **Given** a current roster has already been confirmed and its channel association is still valid
>
> **When** a verification attempt cannot confirm the existing match because FACEIT is temporarily unavailable
>
> **Then** the last confirmed roster remains available for at most 60 seconds from the first unsuccessful attempt in the current interruption, with temporary unavailability indicated in the extension status. Repeated unsuccessful attempts do not extend this interval. If FACEIT confirms the current eligible roster again within the interval, regular display resumes. Otherwise all desktop team icons and open panels and mobile team selectors and open lists disappear at the deadline and become available again only after eligible current match data has been confirmed. A confirmed terminal notification, link change, superseding match or contradictory newer roster invalidates the previous roster without waiting for the deadline.
— `spec.md §5, AC-12b, verbatim` · full text: [spec.md](../spec.md)

### AC-13 — cross-context

> **Given** a FACEIT profile is linked to multiple Twitch channels or separate profiles are linked to different channels
>
> **When** an eligible match is discovered or ends for a linked FACEIT Player ID
>
> **Then** every channel currently linked to a participant in that match receives its corresponding current match state, while channels linked to non-participants are unaffected. Every channel uses the same FACEIT team order for a given match and highlights its own linked player.
— `spec.md §5, AC-13, verbatim` · full text: [spec.md](../spec.md)

## Checklist

- [ ] Run real create_app, current migrations, signed fixture JWTs, webhook header, provider-injected known match responses and controllable clock. Reuse focused unit fixtures and test main paths at public route boundaries rather than duplicating implementation details.
- [ ] Exercise accepted discovery, pregame, eligible complete, trust invalidation, duplicate late/forged and terminal events including in-flight stale result, equal/newer precedence, same-match recovery, expired grace and restart. Verify cross-channel link replacement/unlink and multiple participants independently.
- [ ] Measure paced ≥10 local concurrent reads across ≥2 channels with no FACEIT amplification, p95 ≤500ms read, accepted transition and eligibility timestamps for subsequent integrated UI timing, exact 60s maximum and provider work/limit separation. Capture measured results without using live credentials.
- [ ] Run relevant backend regression tests, record any failed target as actual defect to resolve in owning task.

## Edge cases

| Case | Behaviour |
|---|---|
| Existing channel has valid roster while forged event arrives | Event rejection preserves authorized state. |
| Terminal races delayed provider response | After commit no later read resurrects roster. |
| Different channels linked to same/other members | Own highlight; nonparticipant unaffected; replacement honored. |
| Ten paced sessions | No per-reader provider requests and local read timing is measured. |

## Definition of Done

- [ ] Backend integration and paced load tests prove lifecycle, isolation, expiry, concurrency and p95 read target on migrated disposable SQLite with injected verification.
- [ ] Focused tests for the task's normal entry point or unit boundary are passing.
- [ ] All relevant inlined hard rules are respected.
- [ ] Applicable repository build, lint and test gates are green.
