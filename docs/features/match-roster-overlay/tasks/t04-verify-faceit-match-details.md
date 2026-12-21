---
id: "T4"
title: "Normalize bounded FACEIT match-detail verification outcomes"
layer: "domain"
deps: []
blocks: ["T8"]
acs: ["AC-01", "AC-01b", "AC-02", "AC-06", "AC-11"]
files_hint: ["backend/app/integrations/faceit/client.py", "backend/app/integrations/faceit/match_details.py", "backend/tests/test_faceit_client.py", "backend/tests/test_match_details.py"]
owner: "Backend Lead"
estimate: "7h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T4 — Normalize bounded FACEIT match-detail verification outcomes

## Place in the sequence

- **Blocked by:** —.
- **Blocks:** T8 — Implement deterministic bounded verification and admission policy.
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

Turn trusted current match responses into explicit preparing, complete eligible, terminal, contradictory or unsuccessful outcomes used by the scheduler.

## Inlined context

> The approach is to discover matches automatically from verified FACEIT match lifecycle notifications, associate a confirmed match with the channel link by FACEIT Player ID, and make the two complete teams accessible in the Twitch player from game start until match completion or cancellation. The desktop view contains a left and a right team icon. Hovering an icon reveals its team panel from the corresponding edge. The mobile Twitch extension view offers two team selectors that reveal the five corresponding players on tap. Viewers share the match data for a channel and interact independently on either surface.
— `spec.md §1, committed approach, abridged` · full text: [spec.md](../spec.md)

> app/integrations/faceit/client.py    Reuse bounded HTTP transport; add typed match-detail verification path
— `sad.md §5, module boundary and collaborators, abridged` · full text: [sad.md](../sad.md)

> | Provider verification timeout | ≤ 10 s per FACEIT verification attempt | Simulated unavailable and delayed provider cases |
> | Roster accuracy and isolation | 100% of the planned acceptance cases satisfy roster eligibility, channel isolation and terminal-state invariants | Assert two groups of five distinct player identities, FACEIT team order, linked-player highlight, correct channel, and no resurrection of ended matches |
— `spec.md §6, relevant measured quality targets, abridged` · full text: [spec.md](../spec.md)

> S->>X: Retrieve identified match details within provider deadline
> else Ordinary preparation
> else Confirmed ongoing eligible match
> else Transient failure or incomplete required information
— `sad.md §6, US-01 — Discover and verify a known match, abridged` · full text: [sad.md](../sad.md)

> alt Untrusted or mismatched details identity
> else Trusted later details with invalid team sizes, duplicate identity or missing required values
> else Trusted complete roster missing a previously selected member
— `sad.md §6, US-07 — Reject untrusted input and invalidate contradictory rosters, abridged` · full text: [sad.md](../sad.md)

> **Chosen:** Option 1, confirmed by the project owner. Use the existing SQLite database and shared transaction factory. Model canonical match state, accepted normalized receipts/due verification work, ordered match teams and player membership, and per-player latest-confirmed match/start high-water state. The detailed tables, constraints and migrations belong to data-model. Store two explicit source team positions (observed `faction1` and `faction2`) and ten unique Player IDs / nonempty nicknames from complete eligible match details. Match eligibility includes confirmed `ONGOING` gameplay, reliable positive start time, valid CS2 matchmaking scope, expected match ID and valid two-team structure. The linked Player ID must occur in the selected roster. Preserve source group and player ordering rather than deriving it from nickname or in-game side.
— `adr/0004-store-canonical-match-and-player-selection-state.md §Decision outcome, ADR 0004, abridged` · full text: [0004-store-canonical-match-and-player-selection-state.md](../adr/0004-store-canonical-match-and-player-selection-state.md)

> **Chosen:** Option 1, confirmed by the project owner. Use one asynchronous lifespan-managed loop, backed by durable per-match work records in SQLite. Claim work in a short transaction and verify via shared server-side FACEIT transport outside the write transaction. At most one match verification is in flight across the MVP process, with at most 30 admitted match-verification starts per rolling minute. Use the existing provider request protection (bounded 9.9-second transport deadline within spec's ≤ 10 s, response byte limit, fixed API origin, no redirects, typed outcome parsing). Account for the existing independent configuration quota and honor provider `Retry-After` for the match scheduler as a minimum cooldown. Under quota or provider backpressure, leave work durably due rather than spawning parallel retries.
— `adr/0005-schedule-bounded-match-verification-in-ebs.md §Decision outcome, ADR 0005, abridged` · full text: [0005-schedule-bounded-match-verification-in-ebs.md](../adr/0005-schedule-bounded-match-verification-in-ebs.md)

> | Live FACEIT gameplay detection lag and observation-window exhaustion | High | Use authenticated discovery plus ongoing detail verification; measure actual start-to-visible targets using pre-enrolled real matches, tune observation/cadence within provider budget when evidence warrants. Unknown missed-notification recovery remains roadmap step 6. | Tech Lead |
— `sad.md §11, risk/mitigation hard rules, abridged` · full text: [sad.md](../sad.md)

**Fallback:** If an inlined slice is insufficient, ambiguous or contradicts the current code, read the full named artifact. The upstream text and verified repository behavior are authoritative. Do not invent missing requirements.

## Data delta

No DB changes. The following persisted fields are the input/output mapping or state touched by this task.

| Entity | Columns (type, constraint) |
|---|---|
| `matches` | `faceit_match_id` TEXT (PK, NOT NULL); `lifecycle_state` TEXT (NOT NULL); `gameplay_started_at` INTEGER (nullable); `roster_valid` INTEGER (NOT NULL); `last_eligible_verified_at_ms` INTEGER (nullable); `first_failure_at_ms` INTEGER (nullable); `terminal_observed_at_ms` INTEGER (nullable); `requires_recheck` INTEGER (NOT NULL) |
| `match_teams` | `faceit_match_id` TEXT (PK part, NOT NULL, FK → `matches(faceit_match_id)`); `team_position` INTEGER (PK part, NOT NULL); `team_name` TEXT (nullable) |
| `match_roster_players` | `faceit_match_id` TEXT (PK part, NOT NULL, composite FK part); `faceit_player_id` TEXT (PK part, NOT NULL); `team_position` INTEGER (NOT NULL, composite FK part); `player_position` INTEGER (NOT NULL); `nickname` TEXT (NOT NULL) |
— `data-model.md §Entities, matches, match_teams, match_roster_players, abridged` · full text: [data-model.md](../data-model.md)

## API contract

Internal provider boundary; no new EBS API surface.

> EBS requests `GET https://open.faceit.com/data/v4/matches/{match_id}` only for admitted, known due work. Use the independent server-side FACEIT Data API credential, fixed origin and bounded transport already present in the integration layer. The [FACEIT Data API reference](https://docs.faceit.com/api/data/#tag/Matches) defines this match details resource. The local probe extracted `teams.<faction>.roster[].player_id` and `nickname` and verified ongoing matchmaking with two five-member rosters. Keep API key, payload and upstream error text server-side.
> | `match_id` equals claimed known identity | Required before trusting detail evidence. Mismatch is unsuccessful verification, not contradictory membership evidence. |
> | `game` = `cs2` and `competition_type` = `matchmaking` | Required baseline eligibility scope. No tournament or other mode managed by this increment. |
> | `status` = `ONGOING`, positive integral `started_at` in source epoch seconds | Required for eligible gameplay; confirmed start establishes ordering. Missing/unreliable start means no eligible new roster. |
> | Status explicitly recognized as normal preparation (`CREATED`, `CONFIGURING`, `READY` as initial supported detail-state mapping) | Continue bounded quiet observation. Locally captured details confirm ongoing and finished only, so these pregame detail-state names must be exercised with fixtures and verified during hosted testing. Unknown detail statuses remain unsuccessful verification. Nonterminal lifecycle notifications alone cannot establish gameplay or publish teams. |
> | Trusted terminal status corresponding to finished, cancelled or aborted | Persist terminal state and clear visibility (even if roster fields are absent). Local data confirms finished. Other terminal variants are supported by the documented notifications and require hosted/injected verification. |
> | `teams.faction1` and `teams.faction2` | Explicit source positions 1 and 2. Do not infer position from object order or current gameplay side. Optional `name` gives display label. |
> | Each faction's `roster[]` | Preserve original order with exactly five entries per team. Ten distinct nonempty `player_id` values and nonempty `nickname` values are required. |
> | Missing, incomplete or untrusted required provider information | Retry under bounded work policy. Never publish a partial candidate. A trusted contradictory new roster invalidates affected eligibility immediately, distinct from transport/detail identity verification failure. |
— `contracts/events.md §Provider boundary, match detail verification, abridged` · full text: [events.md](../contracts/events.md)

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

### AC-11 — domain invariant

> **Given** a discovered match has missing nicknames, duplicate player identities, incorrect team sizes, or does not contain the linked FACEIT Player ID
>
> **When** the match details are evaluated for display in the channel
>
> **Then** no desktop team icons or panels and no mobile team selectors or player lists for that match are available in that channel until the two teams and membership are confirmed. A newer trustworthy successful response that contradicts the previously confirmed roster by reporting invalid team sizes, duplicate or missing player identities, missing or empty nicknames, or absence of the linked player invalidates that roster for the affected channel immediately. This authoritative contradiction is distinct from an unsuccessful or untrusted retrieval in AC-12b. Hide its desktop and mobile roster controls and lists until eligible details are confirmed again. Viewers see no fabricated or partial player list.
— `spec.md §5, AC-11, verbatim` · full text: [spec.md](../spec.md)

## Checklist

- [ ] Reuse the existing bounded provider transport, deadline, response size limit, fixed origin, encoded opaque match path, no redirects and Retry-After normalization in FaceitClient. Preserve existing profile lookup/revalidation behavior.
- [ ] Add a typed GET match-details verification method for known match ID only. Parse exact identity, CS2 matchmaking, recognized preparation/ongoing/terminal state, positive integral start, faction1/faction2 and exactly ten distinct valid player IDs/nonempty names in source order.
- [ ] Represent trustworthy affirmative contradictions (including previously ongoing→preparing, missing nicknames, invalid sizes, membership changes) separately from transport, malformed/untrusted, mismatched identity or incomplete initial candidate results. Do not publish pregame or partial roster.
- [ ] Test provider fixtures including real observed field shape, optional team name, non-CS2, status unknown, wrong identity, 404 not terminal, 429/cooldown, timeout, oversized/malformed response and existing profile API regressions.

## Edge cases

| Case | Behaviour |
|---|---|
| Ready before ongoing / positive start | Quiet preparation and no eligible roster. |
| Matching trusted terminal status without teams | Terminal outcome is accepted. |
| Wrong returned match ID or 404 | Unsuccessful verification, never authoritative membership/terminal evidence. |
| Structurally invalid newer trusted roster | Produce contradiction evidence to invalidate immediately, not a fabricated partial list. |

## Definition of Done

- [ ] Typed provider adapter tests cover eligibility, source order, terminal/preparation/contradiction and bounded failure classifications, with existing profile-provider tests green.
- [ ] Focused tests for the task's normal entry point or unit boundary are passing.
- [ ] All relevant inlined hard rules are respected.
- [ ] Applicable repository build, lint and test gates are green.
