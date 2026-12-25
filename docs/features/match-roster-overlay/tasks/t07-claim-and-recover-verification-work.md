---
id: "T7"
title: "Claim due match work and recover abandoned generations"
layer: "infra"
deps: ["T2"]
blocks: ["T9", "T10"]
acs: ["AC-01b", "AC-07", "AC-12b"]
files_hint: ["backend/app/matches/work_repository.py", "backend/tests/test_match_work_repository.py"]
owner: "Backend Lead"
estimate: "6h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T7 — Claim due match work and recover abandoned generations

## Place in the sequence

- **Blocked by:** T2 — Map canonical match, selection and durable work ORM entities.
- **Blocks:** T9 — Commit eligible roster, player precedence and failure state atomically, T10 — Wire lifespan scheduler and independently configured match capabilities.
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

Give the single EBS scheduler a durable due-work claim boundary and restart recovery that never exposes an overdue stale roster.

## Inlined context

> The approach is to discover matches automatically from verified FACEIT match lifecycle notifications, associate a confirmed match with the channel link by FACEIT Player ID, and make the two complete teams accessible in the Twitch player from game start until match completion or cancellation. The desktop view contains a left and a right team icon. Hovering an icon reveals its team panel from the corresponding edge. The mobile Twitch extension view offers two team selectors that reveal the five corresponding players on tap. Viewers share the match data for a channel and interact independently on either surface.
— `spec.md §1, committed approach, abridged` · full text: [spec.md](../spec.md)

> models.py / repository.py         Planned canonical match, player selection, event receipt and work persistence
> service.py / scheduler.py         Planned validation orchestration, terminal/precedence rules and durable rechecks
— `sad.md §5, module boundary and collaborators, abridged` · full text: [sad.md](../sad.md)

> | Provider verification timeout | ≤ 10 s per FACEIT verification attempt | Simulated unavailable and delayed provider cases |
> | Temporary-failure freshness | ≤ 60 s from the first unsuccessful verification of a previously confirmed current roster during one continuous interruption | Inject successive failed verification attempts and verify that desktop and mobile roster controls and any open lists disappear by the original deadline unless an eligible confirmation arrives. Check earlier invalidation by a terminal outcome, channel-link change, superseding match or contradictory roster. |
— `spec.md §6, relevant measured quality targets, abridged` · full text: [spec.md](../spec.md)

> S->>D: Check work generation and conditionally claim due item
> S->>D: Recheck claim, generation and terminal state before conditional commit
> Note over S,D: Limit verification to one in flight and thirty starts per rolling minute, leave work durably due during backpressure and recover abandoned claims on startup
— `sad.md §6, US-01 — Discover and verify a known match, abridged` · full text: [sad.md](../sad.md)

> S->>D: Check generation and conditionally claim active due work
> S->>D: Claim current due retry generation
> else Obsolete generation or fully superseded match
— `sad.md §6, US-07 — Bound temporary unavailability and recover known matches, abridged` · full text: [sad.md](../sad.md)

> - **Candidate preparing:** recheck every five seconds within fifteen minutes from the first accepted discovery for that observation cycle. A normal pre-game response is not temporary unavailability. A valid terminal result stops work. A genuinely later relevant notification may initiate a new bounded cycle after exhaustion; duplicate receipt does not reset the window. - **Eligible current match:** recheck every fifteen seconds while it remains potentially selected for at least one current player high-water, to detect known-match changes and transient provider loss. Confirmed terminal outcomes stop work; fully superseded matches need no active periodic verification. A previous valid selection invalidated by new contradictory details can be reverified without restoring an older selection. - **Transient or incomplete verification:** retry after five, ten and twenty seconds following consecutive failures, while the candidate observation window allows. For a candidate, exhaustion hides all unconfirmed roster data and waits for another relevant notification. For a known previously active match, continue recovery attempts no more frequently than every thirty seconds after that retry series until terminal or full supersession; successful eligible confirmation resets failure and backoff state. Repeated failures do not extend visibility. - **Grace:** transactionally record the UTC instant when the first unsuccessful verification is observed in a continuous provider interruption. The effective deadline is that instant plus the owner-approved 60 seconds. Store it once, never move it forward for subsequent failures. At expiry a read fails closed for that roster and the browser's local expiry closes any displayed list. A valid terminal, link change, newer match or contradictory roster invalidates earlier. A successful eligible verification resets the interruption, and a subsequent distinct outage starts a new interval. - **Work safety:** persist due time, attempt/observation context and a generation/claim marker. Coalesce notifications, prioritize prompt new-match/terminal handling without starving due work, and conditionally commit results only for the claimed current record. On single-worker startup, release abandoned claims and resume due records. A persisted active roster that is overdue for verification after downtime is hidden until rechecked, and restart alone does not start a new failure grace interval. Retain any stored failure deadline. Graceful shutdown stops intake scheduling, cancels outstanding I/O and leaves work recoverable after commit. A failed transaction may be safely retried under the same domain invariants.
— `adr/0005-schedule-bounded-match-verification-in-ebs.md §Decision outcome, ADR 0005, abridged` · full text: [0005-schedule-bounded-match-verification-in-ebs.md](../adr/0005-schedule-bounded-match-verification-in-ebs.md)

> Apply each verification in a short transaction under generation and domain-order predicates; never hold a transaction across provider I/O. The read path derives its result from the **current** `channel_links.faceit_player_id`, player's latest selection, canonical match, membership, terminal state and freshness. Read these as one consistent database snapshot; no channel-specific roster copies or cross-module callback to invalidate a link are required. Link removal/replacement takes effect through subsequent reads. Candidate and active work may exist without current linked channels, so later links can use already known eligible player selections. Keep terminal tombstones and player high-water through the MVP; production retention is a later bounded-policy decision.
— `adr/0004-store-canonical-match-and-player-selection-state.md §Decision outcome, ADR 0004, abridged` · full text: [0004-store-canonical-match-and-player-selection-state.md](../adr/0004-store-canonical-match-and-player-selection-state.md)

> | Single-worker SQLite contention or overdue due work | Medium | Short transactions, bounded claim work, durable file and migration/backup exercises. Monitor SQLite busy and due-work lag. Multiple replicas require a shared claim and quota topology and a database capacity decision before scale. | Tech Lead |
> | Old provider state after longer process outage | Medium | Restore due records, check overdue active state before re-exposure, retain original grace time and terminal/selection history. Do not grant new freshness due to restart. | Tech Lead |
> | Slow or contradictory in-flight results after terminal/newer match | High | Match terminal monotonicity, claim generation and per-player start high-water in atomic transactions; explicit tests for delayed, duplicate and terminal-first events, same-match recovery and different-player independence. | Tech Lead |
— `sad.md §11, risk/mitigation hard rules, abridged` · full text: [sad.md](../sad.md)

**Fallback:** If an inlined slice is insufficient, ambiguous or contradicts the current code, read the full named artifact. The upstream text and verified repository behavior are authoritative. Do not invent missing requirements.

## Data delta

No DB changes. The following persisted fields are the input/output mapping or state touched by this task.

| Entity | Columns (type, constraint) |
|---|---|
| `match_verification_work` | `faceit_match_id` TEXT (PK, NOT NULL, FK → `matches(faceit_match_id)`); `work_state` TEXT (NOT NULL); `generation` INTEGER (NOT NULL); `claimed_generation` INTEGER (nullable); `observation_started_at_ms` INTEGER (nullable); `next_due_at_ms` INTEGER (nullable); `consecutive_failures` INTEGER (NOT NULL); `last_outcome` TEXT (NOT NULL) |
| `matches` | `faceit_match_id` TEXT (PK, NOT NULL); `lifecycle_state` TEXT (NOT NULL); `gameplay_started_at` INTEGER (nullable); `roster_valid` INTEGER (NOT NULL); `last_eligible_verified_at_ms` INTEGER (nullable); `first_failure_at_ms` INTEGER (nullable); `terminal_observed_at_ms` INTEGER (nullable); `requires_recheck` INTEGER (NOT NULL) |
| `player_match_selections` | `faceit_player_id` TEXT (PK, NOT NULL); `latest_faceit_match_id` TEXT (NOT NULL, FK → `matches(faceit_match_id)`); `latest_started_at` INTEGER (NOT NULL) |
— `data-model.md §Entities, match_verification_work, matches, player_match_selections, abridged` · full text: [data-model.md](../data-model.md)

> | `ix_player_match_selections_latest_match` | `latest_faceit_match_id` | US-05/07 check whether any player still references a match for active verification and FK index. |
> | `match_verification_work` PK | `faceit_match_id` | US-01/05/07 coalesce per match, lookup claim, conditionally complete, fence or stop; match FK. |
> | `ix_match_verification_work_due` | `work_state, claimed_generation, next_due_at_ms, faceit_match_id` | US-01/07 select unclaimed scheduled work due by current time in deterministic order. |
— `data-model.md §Indexes, matching query/index rules, abridged` · full text: [data-model.md](../data-model.md)


> **Claim and completion (US-01/05/07).** Select admitted due work deterministically by due time and match ID. The scheduler admission check and provider cooldown are independent, in-memory single-process mechanisms. Select the earliest eligible due item:
— `data-model.md §Transaction and query semantics, Claim and completion, abridged` · full text: [data-model.md](../data-model.md)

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

### AC-07 — domain invariant

> **Given** a linked profile has a confirmed terminal outcome for a previous match or a distinct confirmed current match
>
> **When** a duplicate or late match lifecycle notification for the previous match arrives
>
> **Then** the extension keeps the previous match cleared and preserves any distinct confirmed current match. An ended or superseded match cannot become current again because of an older notification.
— `spec.md §5, AC-07, verbatim` · full text: [spec.md](../spec.md)

### AC-12b — error

> **Given** a current roster has already been confirmed and its channel association is still valid
>
> **When** a verification attempt cannot confirm the existing match because FACEIT is temporarily unavailable
>
> **Then** the last confirmed roster remains available for at most 60 seconds from the first unsuccessful attempt in the current interruption, with temporary unavailability indicated in the extension status. Repeated unsuccessful attempts do not extend this interval. If FACEIT confirms the current eligible roster again within the interval, regular display resumes. Otherwise all desktop team icons and open panels and mobile team selectors and open lists disappear at the deadline and become available again only after eligible current match data has been confirmed. A confirmed terminal notification, link change, superseding match or contradictory newer roster invalidates the previous roster without waiting for the deadline.
— `spec.md §5, AC-12b, verbatim` · full text: [spec.md](../spec.md)

## Checklist

- [ ] Implement indexed deterministic due selection by state/unclaimed/due time and transactional claim CAS, incrementing generation and storing claim marker. Return only committed claim context and do no network I/O in DB transactions.
- [ ] Provide the current-generation completion guard within an application-owned transaction and a conditional clear/stop mechanism consumable by completion repository.
- [ ] On startup after old worker stops, release/fence abandoned claims, preserve stored first failure deadline, mark overdue or abandoned known active eligible roster requires_recheck until successfully verified. Never start discovery of unknown matches from history.
- [ ] Test two claim attempts, stale completion after generation advancement or terminal, provider-admission backpressure without claim loss, startup restart from persisted work and startup hiding at overdue/abandoned boundary.

## Edge cases

| Case | Behaviour |
|---|---|
| Two contenders for same due item | Only one CAS claim succeeds. |
| Restart with outstanding claim | Fence the old claim and make durable work due again. |
| Restart after due active freshness crossed | Roster is hidden until eligible recheck, original grace is not extended. |

## Definition of Done

- [ ] Disposable SQLite work tests pass for due index and CAS, stale-generation guards, abandoned recovery and persisted restart freshness gating.
- [ ] Focused tests for the task's normal entry point or unit boundary are passing.
- [ ] All relevant inlined hard rules are respected.
- [ ] Applicable repository build, lint and test gates are green.
