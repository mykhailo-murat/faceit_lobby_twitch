---
id: "T10"
title: "Wire lifespan scheduler and independently configured match capabilities"
layer: "wiring"
deps: ["T3", "T6", "T7", "T8", "T9"]
blocks: ["T12", "T13"]
acs: ["AC-01", "AC-01b", "AC-06", "AC-12b"]
files_hint: ["backend/app/matches/scheduler.py", "backend/app/matches/settings.py", "backend/app/main.py", "backend/app/matches/__init__.py", "backend/tests/test_match_scheduler.py", "backend/tests/test_match_wiring.py"]
owner: "Backend Lead"
estimate: "7h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T10 — Wire lifespan scheduler and independently configured match capabilities

## Place in the sequence

- **Blocked by:** T3 — Share backend Twitch claim validation and keep action-specific policies, T6 — Atomically persist event receipt, candidate work and terminal disposition, T7 — Claim due match work and recover abandoned generations, T8 — Implement deterministic bounded verification and admission policy, T9 — Commit eligible roster, player precedence and failure state atomically.
- **Blocks:** T12 — Serve authenticated FACEIT webhook intake contract, T13 — Serve the authorized roster read and publish match API schemas.
- **Wave:** 5 (dependency depth, shared-file lanes serialize overlapping changes).
- **Lane:** `backend/app/main.py` with T1, T13; `backend/app/matches/__init__.py` with T12, T13.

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

Run the bounded durable work loop in the actual existing EBS process and expose separately enabled capabilities for match intake, verification and viewer auth.

## Inlined context

> The approach is to discover matches automatically from verified FACEIT match lifecycle notifications, associate a confirmed match with the channel link by FACEIT Player ID, and make the two complete teams accessible in the Twitch player from game start until match completion or cancellation. The desktop view contains a left and a right team icon. Hovering an icon reveals its team panel from the corresponding edge. The mobile Twitch extension view offers two team selectors that reveal the five corresponding players on tap. Viewers share the match data for a channel and interact independently on either surface.
— `spec.md §1, committed approach, abridged` · full text: [spec.md](../spec.md)

> app/main.py                         Existing factory, shared resources and lifecycle-managed match loop
> service.py / scheduler.py         Planned validation orchestration, terminal/precedence rules and durable rechecks
— `sad.md §5, module boundary and collaborators, abridged` · full text: [sad.md](../sad.md)

> | Provider verification timeout | ≤ 10 s per FACEIT verification attempt | Simulated unavailable and delayed provider cases |
> | Roster availability latency | p95 ≤ 10 s after both gameplay and complete roster eligibility can be confirmed through FACEIT | Timestamp provider eligibility confirmation and both desktop team icons or both team selectors in an already opened mobile view during the local integration exercise. In both real test match journeys also measure actual gameplay start to icon availability, including match discovery delay. The acceptable end-to-end detection bound remains an open question. |
— `spec.md §6, relevant measured quality targets, abridged` · full text: [spec.md](../spec.md)

> - **AuthZ/AuthN impact** — Read current roster state only in the authenticated Twitch channel context of the viewer or broadcaster. Accept match lifecycle notifications only from the configured authenticated FACEIT event source. Existing owner-only channel-link permissions continue to govern configuration.
>   - Cross-channel read or mutation — deny attempts outside the authorized channel or role.
>   - Forged, malformed or replayed notifications — reject unauthenticated or malformed notifications and make repeated or outdated legitimate notifications harmless.
— `spec.md §6.1, authentication, authorization and credential constraints, abridged` · full text: [spec.md](../spec.md)

> loop Known candidate with due work and remaining observation budget
> S->>X: Retrieve identified match details within provider deadline
> Note over S,D: Limit verification to one in flight and thirty starts per rolling minute, leave work durably due during backpressure and recover abandoned claims on startup
— `sad.md §6, US-01 — Discover and verify a known match, abridged` · full text: [sad.md](../sad.md)

> and Active provider retry and recovery
> else Obsolete generation or fully superseded match
— `sad.md §6, US-07 — Bound temporary unavailability and recover known matches, abridged` · full text: [sad.md](../sad.md)

> **Chosen:** Option 1, confirmed by the project owner. Use one asynchronous lifespan-managed loop, backed by durable per-match work records in SQLite. Claim work in a short transaction and verify via shared server-side FACEIT transport outside the write transaction. At most one match verification is in flight across the MVP process, with at most 30 admitted match-verification starts per rolling minute. Use the existing provider request protection (bounded 9.9-second transport deadline within spec's ≤ 10 s, response byte limit, fixed API origin, no redirects, typed outcome parsing). Account for the existing independent configuration quota and honor provider `Retry-After` for the match scheduler as a minimum cooldown. Under quota or provider backpressure, leave work durably due rather than spawning parallel retries.
— `adr/0005-schedule-bounded-match-verification-in-ebs.md §Decision outcome, ADR 0005, abridged` · full text: [0005-schedule-bounded-match-verification-in-ebs.md](../adr/0005-schedule-bounded-match-verification-in-ebs.md)

> FACEIT callbacks authenticate with an independent high-entropy server-side secret provisioned through configuration and the `X-Faceit-Webhook-Token` header configured in App Studio, using constant-time comparison before parsing or storage. Fail closed if the secret is unavailable or shares another signing credential. No token in URL, client bundle or log. HTTPS/CORS exact approved Twitch origins apply to viewer requests; webhook authentication does not rely on browser CORS. Apply bounded body/input validation and minimal normalized event storage (ADR 0003). Use independent initialization for authorization, provider transport, channel proof and match webhook configuration so a missing feature-specific secret disables that capability safely without widening another. If match-provider configuration is missing, report roster unavailability and do not publish indefinitely stale data.
— `adr/0006-share-token-validation-and-separate-authorization-policies.md §Decision outcome, ADR 0006, abridged` · full text: [0006-share-token-validation-and-separate-authorization-policies.md](../adr/0006-share-token-validation-and-separate-authorization-policies.md)

> The durable due-work scheduler in ADR 0005 runs inside the EBS lifespan and can resume committed known-match work after restart. A running verification completes with a generation/claim condition so terminal and newer state cannot be overwritten.
— `adr/0003-persist-notifications-before-acknowledging-delivery.md §Decision outcome, ADR 0003, abridged` · full text: [0003-persist-notifications-before-acknowledging-delivery.md](../adr/0003-persist-notifications-before-acknowledging-delivery.md)

> | Live FACEIT gameplay detection lag and observation-window exhaustion | High | Use authenticated discovery plus ongoing detail verification; measure actual start-to-visible targets using pre-enrolled real matches, tune observation/cadence within provider budget when evidence warrants. Unknown missed-notification recovery remains roadmap step 6. | Tech Lead |
> | Old provider state after longer process outage | Medium | Restore due records, check overdue active state before re-exposure, retain original grace time and terminal/selection history. Do not grant new freshness due to restart. | Tech Lead |
> | Single-worker SQLite contention or overdue due work | Medium | Short transactions, bounded claim work, durable file and migration/backup exercises. Monitor SQLite busy and due-work lag. Multiple replicas require a shared claim and quota topology and a database capacity decision before scale. | Tech Lead |
— `sad.md §11, risk/mitigation hard rules, abridged` · full text: [sad.md](../sad.md)

**Fallback:** If an inlined slice is insufficient, ambiguous or contradicts the current code, read the full named artifact. The upstream text and verified repository behavior are authoritative. Do not invent missing requirements.

## Data delta

No DB changes. The following persisted fields are the input/output mapping or state touched by this task.

| Entity | Columns (type, constraint) |
|---|---|
| `match_verification_work` | `faceit_match_id` TEXT (PK, NOT NULL, FK → `matches(faceit_match_id)`); `work_state` TEXT (NOT NULL); `generation` INTEGER (NOT NULL); `claimed_generation` INTEGER (nullable); `observation_started_at_ms` INTEGER (nullable); `next_due_at_ms` INTEGER (nullable); `consecutive_failures` INTEGER (NOT NULL); `last_outcome` TEXT (NOT NULL) |
| `matches` | `faceit_match_id` TEXT (PK, NOT NULL); `lifecycle_state` TEXT (NOT NULL); `gameplay_started_at` INTEGER (nullable); `roster_valid` INTEGER (NOT NULL); `last_eligible_verified_at_ms` INTEGER (nullable); `first_failure_at_ms` INTEGER (nullable); `terminal_observed_at_ms` INTEGER (nullable); `requires_recheck` INTEGER (NOT NULL) |
— `data-model.md §Entities, match_verification_work, matches, abridged` · full text: [data-model.md](../data-model.md)

## API contract

Internal — no API surface.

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

### AC-12b — error

> **Given** a current roster has already been confirmed and its channel association is still valid
>
> **When** a verification attempt cannot confirm the existing match because FACEIT is temporarily unavailable
>
> **Then** the last confirmed roster remains available for at most 60 seconds from the first unsuccessful attempt in the current interruption, with temporary unavailability indicated in the extension status. Repeated unsuccessful attempts do not extend this interval. If FACEIT confirms the current eligible roster again within the interval, regular display resumes. Otherwise all desktop team icons and open panels and mobile team selectors and open lists disappear at the deadline and become available again only after eligible current match data has been confirmed. A confirmed terminal notification, link change, superseding match or contradictory newer roster invalidates the previous roster without waiting for the deadline.
— `spec.md §5, AC-12b, verbatim` · full text: [spec.md](../spec.md)

## Checklist

- [ ] Create the lifespan-managed scheduler using durable claim repository, T8 admission/policy, typed provider client and completion repository. Thread-offload synchronous DB operations and keep all provider I/O outside transactions. Ensure prompt terminal intake is independent of a pending provider call.
- [ ] Initialize independent match settings and Twitch/read, callback and provider capabilities in existing create_app lifespan using shared sessions/HTTPX. Keep existing channel settings/configuration and health compatible. Match secret must be independent and fail closed. Do not auto-load diagnostic probe credentials.
- [ ] On startup perform explicit work recovery before serving relevant snapshots. On shutdown cancel outstanding provider I/O and await safe cleanup without losing committed due work. Preserve one process/one worker topology, monitor sanitized counters and due-work lag.
- [ ] Test with injected provider, test secret and fake clock. Missing each feature-specific credential independently, backpressure, cancellation during verification, boot/shutdown and existing configuration wiring.

## Edge cases

| Case | Behaviour |
|---|---|
| Preview signing secret missing | Viewer read/check capability uses its own valid dependencies; existing configuration remains unavailable as appropriate. |
| Callback secret missing/aliased | Webhook disabled independently, do not widen trust. |
| Provider unavailable while previous usable state exists | Roster state follows verified grace policy; no hidden extra calls. |
| Shutdown during provider I/O | Persisted claim remains recoverable after restart. |

## Definition of Done

- [ ] Lifespan and deterministic scheduler tests prove recoverable work, independent configuration, bounded I/O, cancellation and existing app health/config behavior.
- [ ] Focused tests for the task's normal entry point or unit boundary are passing.
- [ ] All relevant inlined hard rules are respected.
- [ ] Applicable repository build, lint and test gates are green.
