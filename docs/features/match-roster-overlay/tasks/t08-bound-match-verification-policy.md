---
id: "T8"
title: "Implement deterministic bounded verification and admission policy"
layer: "app"
deps: ["T4"]
blocks: ["T9", "T10"]
acs: ["AC-01b", "AC-02", "AC-12b"]
files_hint: ["backend/app/matches/verification_policy.py", "backend/tests/test_match_verification_policy.py"]
owner: "Backend Lead"
estimate: "5h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T8 — Implement deterministic bounded verification and admission policy

## Place in the sequence

- **Blocked by:** T4 — Normalize bounded FACEIT match-detail verification outcomes.
- **Blocks:** T9 — Commit eligible roster, player precedence and failure state atomically, T10 — Wire lifespan scheduler and independently configured match capabilities.
- **Wave:** 2 (dependency depth, shared-file lanes serialize overlapping changes).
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
> **I want** the overlay to present confirmed match data associated with the Twitch channel I am watching
>
> **So that** other channels, incomplete rosters and untrusted notifications cannot mislead me.
— `spec.md §4, US-07, verbatim` · full text: [spec.md](../spec.md)

Compute retry/deadline scheduling for known candidates and previously active matches while keeping provider admission distinct from viewport reads.

## Inlined context

> The approach is to discover matches automatically from verified FACEIT match lifecycle notifications, associate a confirmed match with the channel link by FACEIT Player ID, and make the two complete teams accessible in the Twitch player from game start until match completion or cancellation. The desktop view contains a left and a right team icon. Hovering an icon reveals its team panel from the corresponding edge. The mobile Twitch extension view offers two team selectors that reveal the five corresponding players on tap. Viewers share the match data for a channel and interact independently on either surface.
— `spec.md §1, committed approach, abridged` · full text: [spec.md](../spec.md)

> service.py / scheduler.py         Planned validation orchestration, terminal/precedence rules and durable rechecks
— `sad.md §5, module boundary and collaborators, abridged` · full text: [sad.md](../sad.md)

> | Provider verification timeout | ≤ 10 s per FACEIT verification attempt | Simulated unavailable and delayed provider cases |
> | Temporary-failure freshness | ≤ 60 s from the first unsuccessful verification of a previously confirmed current roster during one continuous interruption | Inject successive failed verification attempts and verify that desktop and mobile roster controls and any open lists disappear by the original deadline unless an eligible confirmation arrives. Check earlier invalidation by a terminal outcome, channel-link change, superseding match or contradictory roster. |
— `spec.md §6, relevant measured quality targets, abridged` · full text: [spec.md](../spec.md)

> S->>D: Schedule observation in five seconds within fifteen-minute window
> Note over S,X: Retry after five, ten and twenty seconds within the observation window and honor provider cooldown
> else Candidate verification exhausted
> Note over S,D: Limit verification to one in flight and thirty starts per rolling minute, leave work durably due during backpressure and recover abandoned claims on startup
— `sad.md §6, US-01 — Discover and verify a known match, abridged` · full text: [sad.md](../sad.md)

> Note over S,X: Retry after five, ten and twenty seconds with one concurrent provider call and honor cooldown
> else Retry series exhausted for active match
> else Further temporary failure within retry series
— `sad.md §6, US-07 — Bound temporary unavailability and recover known matches, abridged` · full text: [sad.md](../sad.md)

> - **Candidate preparing:** recheck every five seconds within fifteen minutes from the first accepted discovery for that observation cycle. A normal pre-game response is not temporary unavailability. A valid terminal result stops work. A genuinely later relevant notification may initiate a new bounded cycle after exhaustion; duplicate receipt does not reset the window. - **Eligible current match:** recheck every fifteen seconds while it remains potentially selected for at least one current player high-water, to detect known-match changes and transient provider loss. Confirmed terminal outcomes stop work; fully superseded matches need no active periodic verification. A previous valid selection invalidated by new contradictory details can be reverified without restoring an older selection. - **Transient or incomplete verification:** retry after five, ten and twenty seconds following consecutive failures, while the candidate observation window allows. For a candidate, exhaustion hides all unconfirmed roster data and waits for another relevant notification. For a known previously active match, continue recovery attempts no more frequently than every thirty seconds after that retry series until terminal or full supersession; successful eligible confirmation resets failure and backoff state. Repeated failures do not extend visibility. - **Grace:** transactionally record the UTC instant when the first unsuccessful verification is observed in a continuous provider interruption. The effective deadline is that instant plus the owner-approved 60 seconds. Store it once, never move it forward for subsequent failures. At expiry a read fails closed for that roster and the browser's local expiry closes any displayed list. A valid terminal, link change, newer match or contradictory roster invalidates earlier. A successful eligible verification resets the interruption, and a subsequent distinct outage starts a new interval. - **Work safety:** persist due time, attempt/observation context and a generation/claim marker. Coalesce notifications, prioritize prompt new-match/terminal handling without starving due work, and conditionally commit results only for the claimed current record. On single-worker startup, release abandoned claims and resume due records. A persisted active roster that is overdue for verification after downtime is hidden until rechecked, and restart alone does not start a new failure grace interval. Retain any stored failure deadline. Graceful shutdown stops intake scheduling, cancels outstanding I/O and leaves work recoverable after commit. A failed transaction may be safely retried under the same domain invariants.
— `adr/0005-schedule-bounded-match-verification-in-ebs.md §Decision outcome, ADR 0005, abridged` · full text: [0005-schedule-bounded-match-verification-in-ebs.md](../adr/0005-schedule-bounded-match-verification-in-ebs.md)

> - **Candidate preparing:** recheck every five seconds within fifteen minutes from the first accepted discovery for that observation cycle. A normal pre-game response is not temporary unavailability. A valid terminal result stops work. A genuinely later relevant notification may initiate a new bounded cycle after exhaustion; duplicate receipt does not reset the window. - **Eligible current match:** recheck every fifteen seconds while it remains potentially selected for at least one current player high-water, to detect known-match changes and transient provider loss. Confirmed terminal outcomes stop work; fully superseded matches need no active periodic verification. A previous valid selection invalidated by new contradictory details can be reverified without restoring an older selection. - **Transient or incomplete verification:** retry after five, ten and twenty seconds following consecutive failures, while the candidate observation window allows. For a candidate, exhaustion hides all unconfirmed roster data and waits for another relevant notification. For a known previously active match, continue recovery attempts no more frequently than every thirty seconds after that retry series until terminal or full supersession; successful eligible confirmation resets failure and backoff state. Repeated failures do not extend visibility. - **Grace:** transactionally record the UTC instant when the first unsuccessful verification is observed in a continuous provider interruption. The effective deadline is that instant plus the owner-approved 60 seconds. Store it once, never move it forward for subsequent failures. At expiry a read fails closed for that roster and the browser's local expiry closes any displayed list. A valid terminal, link change, newer match or contradictory roster invalidates earlier. A successful eligible verification resets the interruption, and a subsequent distinct outage starts a new interval. - **Work safety:** persist due time, attempt/observation context and a generation/claim marker. Coalesce notifications, prioritize prompt new-match/terminal handling without starving due work, and conditionally commit results only for the claimed current record. On single-worker startup, release abandoned claims and resume due records. A persisted active roster that is overdue for verification after downtime is hidden until rechecked, and restart alone does not start a new failure grace interval. Retain any stored failure deadline. Graceful shutdown stops intake scheduling, cancels outstanding I/O and leaves work recoverable after commit. A failed transaction may be safely retried under the same domain invariants.
— `adr/0005-schedule-bounded-match-verification-in-ebs.md §Decision outcome, ADR 0005, abridged` · full text: [0005-schedule-bounded-match-verification-in-ebs.md](../adr/0005-schedule-bounded-match-verification-in-ebs.md)

> - **Candidate preparing:** recheck every five seconds within fifteen minutes from the first accepted discovery for that observation cycle. A normal pre-game response is not temporary unavailability. A valid terminal result stops work. A genuinely later relevant notification may initiate a new bounded cycle after exhaustion; duplicate receipt does not reset the window. - **Eligible current match:** recheck every fifteen seconds while it remains potentially selected for at least one current player high-water, to detect known-match changes and transient provider loss. Confirmed terminal outcomes stop work; fully superseded matches need no active periodic verification. A previous valid selection invalidated by new contradictory details can be reverified without restoring an older selection. - **Transient or incomplete verification:** retry after five, ten and twenty seconds following consecutive failures, while the candidate observation window allows. For a candidate, exhaustion hides all unconfirmed roster data and waits for another relevant notification. For a known previously active match, continue recovery attempts no more frequently than every thirty seconds after that retry series until terminal or full supersession; successful eligible confirmation resets failure and backoff state. Repeated failures do not extend visibility. - **Grace:** transactionally record the UTC instant when the first unsuccessful verification is observed in a continuous provider interruption. The effective deadline is that instant plus the owner-approved 60 seconds. Store it once, never move it forward for subsequent failures. At expiry a read fails closed for that roster and the browser's local expiry closes any displayed list. A valid terminal, link change, newer match or contradictory roster invalidates earlier. A successful eligible verification resets the interruption, and a subsequent distinct outage starts a new interval. - **Work safety:** persist due time, attempt/observation context and a generation/claim marker. Coalesce notifications, prioritize prompt new-match/terminal handling without starving due work, and conditionally commit results only for the claimed current record. On single-worker startup, release abandoned claims and resume due records. A persisted active roster that is overdue for verification after downtime is hidden until rechecked, and restart alone does not start a new failure grace interval. Retain any stored failure deadline. Graceful shutdown stops intake scheduling, cancels outstanding I/O and leaves work recoverable after commit. A failed transaction may be safely retried under the same domain invariants.
— `adr/0005-schedule-bounded-match-verification-in-ebs.md §Decision outcome, ADR 0005, abridged` · full text: [0005-schedule-bounded-match-verification-in-ebs.md](../adr/0005-schedule-bounded-match-verification-in-ebs.md)

> Separate provider budget in ADR 0005 covers at most 30 match-verification starts per minute with one in flight, respecting upstream cooldowns. Preserve the existing channel configuration ten-checks-per-minute policy independently. Use bounded limiter memory, expire old keys/windows and avoid exposing raw identity or token values. These provisional local and hosted-test settings are configurable. Reassess before public release using real provider quota and traffic measurements. Host infrastructure can provide additional limits if required; no shared limiter service is introduced now.
— `adr/0007-limit-viewer-and-webhook-traffic-separately.md §Decision outcome, ADR 0007, abridged` · full text: [0007-limit-viewer-and-webhook-traffic-separately.md](../adr/0007-limit-viewer-and-webhook-traffic-separately.md)

> | Live FACEIT gameplay detection lag and observation-window exhaustion | High | Use authenticated discovery plus ongoing detail verification; measure actual start-to-visible targets using pre-enrolled real matches, tune observation/cadence within provider budget when evidence warrants. Unknown missed-notification recovery remains roadmap step 6. | Tech Lead |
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

### AC-01b — error

> **Given** a match lifecycle notification has identified a candidate match, but FACEIT still reports preparations, its verification is temporarily unavailable, or its details are incomplete
>
> **When** a subsequent verification can be attempted within the defined retry budget
>
> **Then** the extension automatically rechecks the known match until FACEIT confirms gameplay and complete eligible details, a terminal outcome is confirmed, or the defined observation window or failure retry budget is exhausted. A successful confirmation that the match is still preparing is an ordinary pre-game state, with no temporary-unavailability status. Once the match becomes eligible, the corresponding desktop team icons or mobile team selectors are available. If required information remains unavailable or incomplete after the failure retry budget is exhausted, the unconfirmed roster remains hidden and temporary unavailability is reported; a later relevant notification may trigger another verification attempt. This does not require discovery of a match whose notifications were never received.
— `spec.md §5, AC-01b, verbatim` · full text: [spec.md](../spec.md)

### AC-02 — domain invariant

> **Given** the extension has identified a linked player's match and FACEIT reports that the match is still preparing for gameplay
>
> **When** its match roster becomes available before game start
>
> **Then** desktop team icons and panels remain hidden and the mobile extension offers no team selections or player lists until FACEIT confirms gameplay and the complete eligible roster. Creation or readiness alone does not establish gameplay. The discovered match is rechecked as described in AC-01b during its pre-game observation window. If a subsequent trustworthy current evaluation of a previously confirmed match affirmatively reports ordinary preparation instead of ongoing gameplay, that roster loses eligibility immediately and both surfaces close its lists. Restore only after a fresh eligible ongoing confirmation for the still-latest, nonterminal match. An unsuccessful or inconclusive retrieval follows the temporary-failure behavior in AC-12b.
— `spec.md §5, AC-02, verbatim` · full text: [spec.md](../spec.md)

### AC-12b — error

> **Given** a current roster has already been confirmed and its channel association is still valid
>
> **When** a verification attempt cannot confirm the existing match because FACEIT is temporarily unavailable
>
> **Then** the last confirmed roster remains available for at most 60 seconds from the first unsuccessful attempt in the current interruption, with temporary unavailability indicated in the extension status. Repeated unsuccessful attempts do not extend this interval. If FACEIT confirms the current eligible roster again within the interval, regular display resumes. Otherwise all desktop team icons and open panels and mobile team selectors and open lists disappear at the deadline and become available again only after eligible current match data has been confirmed. A confirmed terminal notification, link change, superseding match or contradictory newer roster invalidates the previous roster without waiting for the deadline.
— `spec.md §5, AC-12b, verbatim` · full text: [spec.md](../spec.md)

## Checklist

- [ ] Use injected clock and pure decision values for five-second pregame checks within fifteen minutes, fifteen-second active cadence, failure backoff 5/10/20 seconds (four consecutive failed attempts maximum for candidates), and thirty-second minimum active recovery after series exhaustion.
- [ ] Implement process-local provider admission guard at one concurrent verification and 30 starts in a rolling minute, honoring a valid upstream cooldown as a minimum. Work left due during backpressure must not count as failure or advance observation/grace on its own.
- [ ] Return explicit next due/stop/exhaustion policy outcomes with saturated consecutive-failure counter. Distinguish known active history from never-eligible candidate, reset failure progression on successful verification and never extend fixed grace.
- [ ] Test exact boundary, no early retry, ordinary preparation exhaustion vs failed candidate exhaustion, later relevant cycle, active limited recovery, provider quota/cooldown and bounded memory.

## Edge cases

| Case | Behaviour |
|---|---|
| Pregame at observation deadline | Stop quiet candidate work with no temporary failure status. |
| Four consecutive candidate failures | Exhaust candidate; later genuine event may restart observation. |
| Previously active after same retry series | Keep limited recovery no faster than thirty seconds until terminal/full supersession. |
| Quota/cooldown active | No provider start and work remains due. |

## Definition of Done

- [ ] Fake-clock policy tests prove all accepted observation, retry and admission bounds and the fixed first-failure rule.
- [ ] Focused tests for the task's normal entry point or unit boundary are passing.
- [ ] All relevant inlined hard rules are respected.
- [ ] Applicable repository build, lint and test gates are green.
