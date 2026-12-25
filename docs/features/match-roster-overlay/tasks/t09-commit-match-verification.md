---
id: "T9"
title: "Commit eligible roster, player precedence and failure state atomically"
layer: "infra"
deps: ["T6", "T7", "T8"]
blocks: ["T10", "T11"]
acs: ["AC-01", "AC-02", "AC-06", "AC-07", "AC-07b", "AC-11", "AC-12b", "AC-13"]
files_hint: ["backend/app/matches/verification_repository.py", "backend/tests/test_match_verification_repository.py"]
owner: "Backend Lead"
estimate: "8h"
context_budget: "L"   # justified: claim-fenced roster, selection, work and invalidation must commit atomically; splitting the transaction would violate invariants
status: "done"
step: "COMMIT"
---

# T9 — Commit eligible roster, player precedence and failure state atomically

## Place in the sequence

- **Blocked by:** T6 — Atomically persist event receipt, candidate work and terminal disposition, T7 — Claim due match work and recover abandoned generations, T8 — Implement deterministic bounded verification and admission policy.
- **Blocks:** T10 — Wire lifespan scheduler and independently configured match capabilities, T11 — Resolve current channel roster in one authorized consistent snapshot.
- **Wave:** 4 (dependency depth, shared-file lanes serialize overlapping changes).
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

Publish only trusted complete roster state and preserve latest confirmed player selection across overlapping, ended, invalid and failed matches.

## Inlined context

> The approach is to discover matches automatically from verified FACEIT match lifecycle notifications, associate a confirmed match with the channel link by FACEIT Player ID, and make the two complete teams accessible in the Twitch player from game start until match completion or cancellation. The desktop view contains a left and a right team icon. Hovering an icon reveals its team panel from the corresponding edge. The mobile Twitch extension view offers two team selectors that reveal the five corresponding players on tap. Viewers share the match data for a channel and interact independently on either surface.
— `spec.md §1, committed approach, abridged` · full text: [spec.md](../spec.md)

> models.py / repository.py         Planned canonical match, player selection, event receipt and work persistence
> service.py / scheduler.py         Planned validation orchestration, terminal/precedence rules and durable rechecks
— `sad.md §5, module boundary and collaborators, abridged` · full text: [sad.md](../sad.md)

> | Roster accuracy and isolation | 100% of the planned acceptance cases satisfy roster eligibility, channel isolation and terminal-state invariants | Assert two groups of five distinct player identities, FACEIT team order, linked-player highlight, correct channel, and no resurrection of ended matches |
> | Temporary-failure freshness | ≤ 60 s from the first unsuccessful verification of a previously confirmed current roster during one continuous interruption | Inject successive failed verification attempts and verify that desktop and mobile roster controls and any open lists disappear by the original deadline unless an eligible confirmation arrives. Check earlier invalidation by a terminal outcome, channel-link change, superseding match or contradictory roster. |
— `spec.md §6, relevant measured quality targets, abridged` · full text: [spec.md](../spec.md)

> S->>D: Reject obsolete completion when terminal mutation committed
> S->>D: Compare start against each player's durable high-water and current selection
> alt Strictly newer confirmed start for affected player
> else Equal, older or indeterminate ordering
— `sad.md §6, US-05 — Apply terminal outcomes and newer-match precedence, abridged` · full text: [sad.md](../sad.md)

> else Trusted later details with invalid team sizes, duplicate identity or missing required values
> S->>D: Invalidate removed player's eligibility and retain valid membership for others
> S->>D: Conditionally confirm roster and member eligibility using current generation and precedence
— `sad.md §6, US-07 — Reject untrusted input and invalidate contradictory rosters, abridged` · full text: [sad.md](../sad.md)

> S->>D: Conditionally set first failure time only if interruption is new
> alt Same current eligible match confirmed
> else Further temporary failure within retry series
> else Trusted terminal or contradictory result
— `sad.md §6, US-07 — Bound temporary unavailability and recover known matches, abridged` · full text: [sad.md](../sad.md)

> Set player selection from eligible matches by reliable gameplay start, never event receipt time. A newer confirmed match advances that player's high-water even if the previous match has not ended. Equal/unknown start ordering does not replace a still-eligible existing selection. Preserve the high-water after terminal outcome, removal or invalidity so an older match cannot be restored. A match-wide terminal outcome disqualifies it for every player, but supersession is player-specific. A valid later verification may recover the same selected match after temporary failure or structural invalidation, provided it is still the latest selection and nonterminal. A successful newer contradictory membership result invalidates the affected player's roster selection without erasing high-water; a structurally invalid match invalidates visibility for all affected participants. A match details identity mismatch is not trusted as evidence of membership.
— `adr/0004-store-canonical-match-and-player-selection-state.md §Decision outcome, ADR 0004, abridged` · full text: [0004-store-canonical-match-and-player-selection-state.md](../adr/0004-store-canonical-match-and-player-selection-state.md)

> - **Candidate preparing:** recheck every five seconds within fifteen minutes from the first accepted discovery for that observation cycle. A normal pre-game response is not temporary unavailability. A valid terminal result stops work. A genuinely later relevant notification may initiate a new bounded cycle after exhaustion; duplicate receipt does not reset the window. - **Eligible current match:** recheck every fifteen seconds while it remains potentially selected for at least one current player high-water, to detect known-match changes and transient provider loss. Confirmed terminal outcomes stop work; fully superseded matches need no active periodic verification. A previous valid selection invalidated by new contradictory details can be reverified without restoring an older selection. - **Transient or incomplete verification:** retry after five, ten and twenty seconds following consecutive failures, while the candidate observation window allows. For a candidate, exhaustion hides all unconfirmed roster data and waits for another relevant notification. For a known previously active match, continue recovery attempts no more frequently than every thirty seconds after that retry series until terminal or full supersession; successful eligible confirmation resets failure and backoff state. Repeated failures do not extend visibility. - **Grace:** transactionally record the UTC instant when the first unsuccessful verification is observed in a continuous provider interruption. The effective deadline is that instant plus the owner-approved 60 seconds. Store it once, never move it forward for subsequent failures. At expiry a read fails closed for that roster and the browser's local expiry closes any displayed list. A valid terminal, link change, newer match or contradictory roster invalidates earlier. A successful eligible verification resets the interruption, and a subsequent distinct outage starts a new interval. - **Work safety:** persist due time, attempt/observation context and a generation/claim marker. Coalesce notifications, prioritize prompt new-match/terminal handling without starving due work, and conditionally commit results only for the claimed current record. On single-worker startup, release abandoned claims and resume due records. A persisted active roster that is overdue for verification after downtime is hidden until rechecked, and restart alone does not start a new failure grace interval. Retain any stored failure deadline. Graceful shutdown stops intake scheduling, cancels outstanding I/O and leaves work recoverable after commit. A failed transaction may be safely retried under the same domain invariants.
— `adr/0005-schedule-bounded-match-verification-in-ebs.md §Decision outcome, ADR 0005, abridged` · full text: [0005-schedule-bounded-match-verification-in-ebs.md](../adr/0005-schedule-bounded-match-verification-in-ebs.md)

> - **Candidate preparing:** recheck every five seconds within fifteen minutes from the first accepted discovery for that observation cycle. A normal pre-game response is not temporary unavailability. A valid terminal result stops work. A genuinely later relevant notification may initiate a new bounded cycle after exhaustion; duplicate receipt does not reset the window. - **Eligible current match:** recheck every fifteen seconds while it remains potentially selected for at least one current player high-water, to detect known-match changes and transient provider loss. Confirmed terminal outcomes stop work; fully superseded matches need no active periodic verification. A previous valid selection invalidated by new contradictory details can be reverified without restoring an older selection. - **Transient or incomplete verification:** retry after five, ten and twenty seconds following consecutive failures, while the candidate observation window allows. For a candidate, exhaustion hides all unconfirmed roster data and waits for another relevant notification. For a known previously active match, continue recovery attempts no more frequently than every thirty seconds after that retry series until terminal or full supersession; successful eligible confirmation resets failure and backoff state. Repeated failures do not extend visibility. - **Grace:** transactionally record the UTC instant when the first unsuccessful verification is observed in a continuous provider interruption. The effective deadline is that instant plus the owner-approved 60 seconds. Store it once, never move it forward for subsequent failures. At expiry a read fails closed for that roster and the browser's local expiry closes any displayed list. A valid terminal, link change, newer match or contradictory roster invalidates earlier. A successful eligible verification resets the interruption, and a subsequent distinct outage starts a new interval. - **Work safety:** persist due time, attempt/observation context and a generation/claim marker. Coalesce notifications, prioritize prompt new-match/terminal handling without starving due work, and conditionally commit results only for the claimed current record. On single-worker startup, release abandoned claims and resume due records. A persisted active roster that is overdue for verification after downtime is hidden until rechecked, and restart alone does not start a new failure grace interval. Retain any stored failure deadline. Graceful shutdown stops intake scheduling, cancels outstanding I/O and leaves work recoverable after commit. A failed transaction may be safely retried under the same domain invariants.
— `adr/0005-schedule-bounded-match-verification-in-ebs.md §Decision outcome, ADR 0005, abridged` · full text: [0005-schedule-bounded-match-verification-in-ebs.md](../adr/0005-schedule-bounded-match-verification-in-ebs.md)

> | Single-worker SQLite contention or overdue due work | Medium | Short transactions, bounded claim work, durable file and migration/backup exercises. Monitor SQLite busy and due-work lag. Multiple replicas require a shared claim and quota topology and a database capacity decision before scale. | Tech Lead |
> | Slow or contradictory in-flight results after terminal/newer match | High | Match terminal monotonicity, claim generation and per-player start high-water in atomic transactions; explicit tests for delayed, duplicate and terminal-first events, same-match recovery and different-player independence. | Tech Lead |
— `sad.md §11, risk/mitigation hard rules, abridged` · full text: [sad.md](../sad.md)

**Fallback:** If an inlined slice is insufficient, ambiguous or contradicts the current code, read the full named artifact. The upstream text and verified repository behavior are authoritative. Do not invent missing requirements.

## Data delta

No DB changes. The following persisted fields are the input/output mapping or state touched by this task.

| Entity | Columns (type, constraint) |
|---|---|
| `matches` | `faceit_match_id` TEXT (PK, NOT NULL); `lifecycle_state` TEXT (NOT NULL); `gameplay_started_at` INTEGER (nullable); `roster_valid` INTEGER (NOT NULL); `last_eligible_verified_at_ms` INTEGER (nullable); `first_failure_at_ms` INTEGER (nullable); `terminal_observed_at_ms` INTEGER (nullable); `requires_recheck` INTEGER (NOT NULL) |
| `match_teams` | `faceit_match_id` TEXT (PK part, NOT NULL, FK → `matches(faceit_match_id)`); `team_position` INTEGER (PK part, NOT NULL); `team_name` TEXT (nullable) |
| `match_roster_players` | `faceit_match_id` TEXT (PK part, NOT NULL, composite FK part); `faceit_player_id` TEXT (PK part, NOT NULL); `team_position` INTEGER (NOT NULL, composite FK part); `player_position` INTEGER (NOT NULL); `nickname` TEXT (NOT NULL) |
| `player_match_selections` | `faceit_player_id` TEXT (PK, NOT NULL); `latest_faceit_match_id` TEXT (NOT NULL, FK → `matches(faceit_match_id)`); `latest_started_at` INTEGER (NOT NULL) |
| `match_verification_work` | `faceit_match_id` TEXT (PK, NOT NULL, FK → `matches(faceit_match_id)`); `work_state` TEXT (NOT NULL); `generation` INTEGER (NOT NULL); `claimed_generation` INTEGER (nullable); `observation_started_at_ms` INTEGER (nullable); `next_due_at_ms` INTEGER (nullable); `consecutive_failures` INTEGER (NOT NULL); `last_outcome` TEXT (NOT NULL) |
| `match_candidate_players` | `faceit_match_id` TEXT (PK part, NOT NULL, FK → `matches(faceit_match_id)`); `faceit_player_id` TEXT (PK part, NOT NULL) |
— `data-model.md §Entities, matches, match_teams, match_roster_players, player_match_selections, match_verification_work, match_candidate_players, abridged` · full text: [data-model.md](../data-model.md)

> | `matches` PK | `faceit_match_id` | US-01/05/07 match lookup on notification/terminal, completion and selected roster snapshot. |
> | `match_roster_players` PK | `faceit_match_id, faceit_player_id` | US-03/07 linked player membership check and distinct players within match; AC-11/13. |
> | `match_roster_players` UNIQUE | `faceit_match_id, team_position, player_position` | US-02/03 ordered team members, unique positions, team composite FK indexed. |
> | `player_match_selections` PK | `faceit_player_id` | US-01/03/05/07 lookup and conditional high-water upsert for each player. |
> | `ix_player_match_selections_latest_match` | `latest_faceit_match_id` | US-05/07 check whether any player still references a match for active verification and FK index. |
— `data-model.md §Indexes, matching query/index rules, abridged` · full text: [data-model.md](../data-model.md)


> **Eligible roster and selection (US-01/05/07).** Validate match identity, supported CS2 matchmaking, explicit ongoing status, reliable gameplay start, source team positions and complete membership before database replacement. Delete child players before replacing teams where necessary, then insert complete ordered teams and players. For each participant, advance or retain high-water as follows:
— `data-model.md §Transaction and query semantics, Eligible roster and selection, abridged` · full text: [data-model.md](../data-model.md)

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

### AC-02 — domain invariant

> **Given** the extension has identified a linked player's match and FACEIT reports that the match is still preparing for gameplay
>
> **When** its match roster becomes available before game start
>
> **Then** desktop team icons and panels remain hidden and the mobile extension offers no team selections or player lists until FACEIT confirms gameplay and the complete eligible roster. Creation or readiness alone does not establish gameplay. The discovered match is rechecked as described in AC-01b during its pre-game observation window. If a subsequent trustworthy current evaluation of a previously confirmed match affirmatively reports ordinary preparation instead of ongoing gameplay, that roster loses eligibility immediately and both surfaces close its lists. Restore only after a fresh eligible ongoing confirmation for the still-latest, nonterminal match. An unsuccessful or inconclusive retrieval follows the temporary-failure behavior in AC-12b.
— `spec.md §5, AC-02, verbatim` · full text: [spec.md](../spec.md)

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

- [ ] Under a single guarded completion transaction, require committed current claim/generation and nonterminal domain state. Replace complete source-ordered canonical teams/members atomically, then advance participant selection only for same latest match or strictly greater reliable start. Keep high-water after invalidity or termination.
- [ ] On trustworthy structural contradiction (including missing/blank nickname or affirmative preparation for previously ongoing match), immediately invalidate affected eligibility. Complete valid membership removal invalidates only removed player's membership while retaining high-water. Terminal trusted result wins. Untrusted mismatch/transport failure instead records first failure once.
- [ ] Apply T8 schedule outcome and clear claim/update next due in same transaction. Reset failure and startup guard on eligible recovery. Preserve first continuous interruption time on repeats, stop periodic work when fully superseded, reconcile hints from trusted evidence.
- [ ] Use real SQLite tests for all atomic mutations, rollback/ambiguous commit fencing, in-flight terminal, equal start after terminal, shared players across matches, same-match recovery vs superseded stale result, fixed grace and no partial roster.

## Edge cases

| Case | Behaviour |
|---|---|
| Different equal or older start after current roster hidden/terminal | Latest high-water still forbids the distinct replacement. |
| Trusted missing/empty name or authoritative preparation after ongoing | Hide immediately, with no grace for the contradiction. |
| Terminal commits between provider request and completion | Obsolete result cannot resurrect canonical or player state. |
| One participant superseded or removed | Other eligible participants of old match remain independently valid. |
| Continuous outage | First observation fixes 60 seconds, repeats do not extend. |

## Definition of Done

- [ ] Guarded real-SQLite completion tests pass for atomic roster replacement, strictly newer precedence, terminal race, trust classification, membership, grace and rollback.
- [ ] Focused tests for the task's normal entry point or unit boundary are passing.
- [ ] All relevant inlined hard rules are respected.
- [ ] Applicable repository build, lint and test gates are green.
