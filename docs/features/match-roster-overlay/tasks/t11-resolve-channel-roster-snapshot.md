---
id: "T11"
title: "Resolve current channel roster in one authorized consistent snapshot"
layer: "app"
deps: ["T2", "T6", "T9"]
blocks: ["T13"]
acs: ["AC-04", "AC-06", "AC-08", "AC-11", "AC-12", "AC-12b", "AC-13"]
files_hint: ["backend/app/matches/read_repository.py", "backend/app/matches/roster_service.py", "backend/tests/test_match_roster_read.py"]
owner: "Backend Lead"
estimate: "7h"
context_budget: "L"   # justified: one consistent current-link read must project membership, visibility, freshness, hints and each exact eligibility/invalidity branch together
status: "done"
step: "COMMIT"
---

# T11 — Resolve current channel roster in one authorized consistent snapshot

## Place in the sequence

- **Blocked by:** T2 — Map canonical match, selection and durable work ORM entities, T6 — Atomically persist event receipt, candidate work and terminal disposition, T9 — Commit eligible roster, player precedence and failure state atomically.
- **Blocks:** T13 — Serve the authorized roster read and publish match API schemas.
- **Wave:** 5 (dependency depth, shared-file lanes serialize overlapping changes).
- **Lane:** Own lane. No shared planned files with other tasks..

## Why (user story)

> **As a** Viewer
>
> **I want** to open the stream during an already discovered current match and immediately have both team selections available on my viewer surface
>
> **So that** I can identify players even if I missed the match start.
— `spec.md §4, US-03, verbatim` · full text: [spec.md](../spec.md)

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

Project the current saved channel association and latest verified membership into a safe eligible, hidden or temporary-failure snapshot without per-viewer provider calls.

## Inlined context

> The approach is to discover matches automatically from verified FACEIT match lifecycle notifications, associate a confirmed match with the channel link by FACEIT Player ID, and make the two complete teams accessible in the Twitch player from game start until match completion or cancellation. The desktop view contains a left and a right team icon. Hovering an icon reveals its team panel from the corresponding edge. The mobile Twitch extension view offers two team selectors that reveal the five corresponding players on tap. Viewers share the match data for a channel and interact independently on either surface.
— `spec.md §1, committed approach, abridged` · full text: [spec.md](../spec.md)

> app/channels/                       Existing link, owner route and repository; retain schema and semantics
> models.py / repository.py         Planned canonical match, player selection, event receipt and work persistence
— `sad.md §5, module boundary and collaborators, abridged` · full text: [sad.md](../sad.md)

> | Viewer-state read latency | p95 ≤ 500 ms for ten concurrent local viewer sessions once eligible match state is known | Measure channel-authorized state reads in the local concurrent acceptance exercise |
> | Roster accuracy and isolation | 100% of the planned acceptance cases satisfy roster eligibility, channel isolation and terminal-state invariants | Assert two groups of five distinct player identities, FACEIT team order, linked-player highlight, correct channel, and no resurrection of ended matches |
> | Temporary-failure freshness | ≤ 60 s from the first unsuccessful verification of a previously confirmed current roster during one continuous interruption | Inject successive failed verification attempts and verify that desktop and mobile roster controls and any open lists disappear by the original deadline unless an eligible confirmation arrives. Check earlier invalidation by a terminal outcome, channel-link change, superseding match or contradictory roster. |
— `spec.md §6, relevant measured quality targets, abridged` · full text: [spec.md](../spec.md)

> S->>D: Read channel link, player selection, canonical match, membership and freshness in one snapshot
> S-->>V: Return source-ordered teams, own linked-player highlight and freshness
> else No eligible roster
> Note over S,D: Read each channel through its own current link, including multiple links to one player. Channels of unrelated players remain unaffected and viewer reads never initiate provider verification
— `sad.md §6, US-03/07 — Read the authorized current snapshot, abridged` · full text: [sad.md](../sad.md)

> S->>D: Read effective link and eligible selection together
> alt Link removed
> else Replacement with known eligible match
— `sad.md §6, US-06/07 — Follow the effective channel link, abridged` · full text: [sad.md](../sad.md)

> alt Within original grace and otherwise eligible
> else No eligible roster due to temporary failure or expiry
> else Terminal, superseding, link or contradictory state
— `sad.md §6, US-07 — Bound temporary unavailability and recover known matches, abridged` · full text: [sad.md](../sad.md)

> Apply each verification in a short transaction under generation and domain-order predicates; never hold a transaction across provider I/O. The read path derives its result from the **current** `channel_links.faceit_player_id`, player's latest selection, canonical match, membership, terminal state and freshness. Read these as one consistent database snapshot; no channel-specific roster copies or cross-module callback to invalidate a link are required. Link removal/replacement takes effect through subsequent reads. Candidate and active work may exist without current linked channels, so later links can use already known eligible player selections. Keep terminal tombstones and player high-water through the MVP; production retention is a later bounded-policy decision.
— `adr/0004-store-canonical-match-and-player-selection-state.md §Decision outcome, ADR 0004, abridged` · full text: [0004-store-canonical-match-and-player-selection-state.md](../adr/0004-store-canonical-match-and-player-selection-state.md)

> Return the current match identity and eligibility/failure state including the remaining grace interval when applicable. The server enforces expiry at read time; the client schedules local hiding using the remaining grace interval conservatively measured from request start so it cannot exceed the server deadline. A valid newer response can restore visibility. When channel context becomes invalid or a roster read itself fails, clear displayed data and surface an appropriate hidden/unavailable state until a successful authorized read. This distinct failure path does not extend the FACEIT grace period. Verify a hung-read case with an unresolved transport promise from a previously healthy snapshot and ensure deadline expiry clears and later successful authorized reads restore the correct state. Reset the selected team when the match or linked player changes, becomes ineligible or the host is reopened.
— `adr/0002-poll-channel-roster-state-every-three-seconds.md §Decision outcome, ADR 0002, abridged` · full text: [0002-poll-channel-roster-state-every-three-seconds.md](../adr/0002-poll-channel-roster-state-every-three-seconds.md)

> | Single-worker SQLite contention or overdue due work | Medium | Short transactions, bounded claim work, durable file and migration/backup exercises. Monitor SQLite busy and due-work lag. Multiple replicas require a shared claim and quota topology and a database capacity decision before scale. | Tech Lead |
> | Old provider state after longer process outage | Medium | Restore due records, check overdue active state before re-exposure, retain original grace time and terminal/selection history. Do not grant new freshness due to restart. | Tech Lead |
— `sad.md §11, risk/mitigation hard rules, abridged` · full text: [sad.md](../sad.md)

**Fallback:** If an inlined slice is insufficient, ambiguous or contradicts the current code, read the full named artifact. The upstream text and verified repository behavior are authoritative. Do not invent missing requirements.

## Data delta

No DB changes. The following persisted fields are the input/output mapping or state touched by this task.

| Entity | Columns (type, constraint) |
|---|---|
| `channel_links` | `twitch_channel_id` TEXT (PK, NOT NULL); `faceit_player_id` TEXT (NOT NULL); `faceit_nickname` TEXT (NOT NULL); `faceit_profile_url` TEXT (NOT NULL) |
| `player_match_selections` | `faceit_player_id` TEXT (PK, NOT NULL); `latest_faceit_match_id` TEXT (NOT NULL, FK → `matches(faceit_match_id)`); `latest_started_at` INTEGER (NOT NULL) |
| `matches` | `faceit_match_id` TEXT (PK, NOT NULL); `lifecycle_state` TEXT (NOT NULL); `gameplay_started_at` INTEGER (nullable); `roster_valid` INTEGER (NOT NULL); `last_eligible_verified_at_ms` INTEGER (nullable); `first_failure_at_ms` INTEGER (nullable); `terminal_observed_at_ms` INTEGER (nullable); `requires_recheck` INTEGER (NOT NULL) |
| `match_teams` | `faceit_match_id` TEXT (PK part, NOT NULL, FK → `matches(faceit_match_id)`); `team_position` INTEGER (PK part, NOT NULL); `team_name` TEXT (nullable) |
| `match_roster_players` | `faceit_match_id` TEXT (PK part, NOT NULL, composite FK part); `faceit_player_id` TEXT (PK part, NOT NULL); `team_position` INTEGER (NOT NULL, composite FK part); `player_position` INTEGER (NOT NULL); `nickname` TEXT (NOT NULL) |
| `match_verification_work` | `faceit_match_id` TEXT (PK, NOT NULL, FK → `matches(faceit_match_id)`); `work_state` TEXT (NOT NULL); `generation` INTEGER (NOT NULL); `claimed_generation` INTEGER (nullable); `observation_started_at_ms` INTEGER (nullable); `next_due_at_ms` INTEGER (nullable); `consecutive_failures` INTEGER (NOT NULL); `last_outcome` TEXT (NOT NULL) |
| `match_candidate_players` | `faceit_match_id` TEXT (PK part, NOT NULL, FK → `matches(faceit_match_id)`); `faceit_player_id` TEXT (PK part, NOT NULL) |
— `data-model.md §Entities, channel_links, player_match_selections, matches, match_teams, match_roster_players, match_verification_work, match_candidate_players, abridged` · full text: [data-model.md](../data-model.md)

> | `channel_links` PK (existing) | `twitch_channel_id` | US-03/06/07 authorized current snapshot and unchanged channel configuration. |
> | `match_roster_players` PK | `faceit_match_id, faceit_player_id` | US-03/07 linked player membership check and distinct players within match; AC-11/13. |
> | `match_roster_players` UNIQUE | `faceit_match_id, team_position, player_position` | US-02/03 ordered team members, unique positions, team composite FK indexed. |
> | `ix_match_candidate_players_player` | `faceit_player_id, faceit_match_id` | US-03/07 lookup relevant pending or failed candidates by current linked player. |
— `data-model.md §Indexes, matching query/index rules, abridged` · full text: [data-model.md](../data-model.md)


> **Current-link snapshot (US-03/06/07, AC-04/08/09/11/12b/13).** Derive the key solely from verified Twitch claims. Read current link, latest selection, canonical state, linked membership and ordered roster in one consistent database snapshot. One joined SELECT (or an explicit read transaction begun before the first SELECT) is required. Do not rely on implicit SQLite legacy-transaction behavior across multiple SELECTs. The following joined query returns selection and roster state only for the authorized channel. A missing link means unconfigured; an absent latest selection or member means no eligible roster. Even though rows may contain retained canonical data, the service must expose players only after the eligibility predicates are satisfied.
— `data-model.md §Transaction and query semantics, Current-link snapshot, abridged` · full text: [data-model.md](../data-model.md)

## API contract

- `GET /api/v1/channels/{channel_id}/match-roster` (`getChannelRoster`). Path channel_id must equal the signed channel. JWT bearer, viewer/moderator/broadcaster in own channel. Read-only, no-store.
- `available`: roster present, grace_remaining_ms null. `temporarily_unavailable` with eligible roster: grace_remaining_ms 1–60000 integer; hidden states unconfigured, no_match, preparing, invalid_roster, temporarily_unavailable: roster null and grace null.
- Roster fields: faceit_match_id, linked_faceit_player_id, teams. Teams exactly 2 ordered positions [1, 2]; team fields team_position, team_name, players. Each has exactly 5 players, fields faceit_player_id, nickname, all ten IDs distinct and exactly one matches linked_faceit_player_id. team_name nullable.
- Responses: `200` ChannelRosterState (Cache-Control), `401` `matches.invalid_token` (Cache-Control, WWW-Authenticate), `403` `matches.access_denied` (Cache-Control), `429` `matches.roster_rate_limited` (Cache-Control, Retry-After), `500` `matches.storage_read_failed` (Cache-Control), `503` `matches.authorization_unavailable` (Cache-Control).
— `contracts/openapi.yaml §paths/components, operationId getChannelRoster, abridged` · full text: [openapi.yaml](../contracts/openapi.yaml)

## Acceptance criteria

### AC-04 — happy

> **Given** a current match and its complete match roster are already known to the extension
>
> **When** a Viewer joins the stream or reloads the extension during gameplay
>
> **Then** both desktop team icons are available with their panels initially closed, or both mobile team selectors are available with neither player list expanded when the mobile extension opens. The Viewer can reveal the corresponding current team without waiting for another match lifecycle notification or a new match.
— `spec.md §5, AC-04, verbatim` · full text: [spec.md](../spec.md)

### AC-06 — happy

> **Given** the current match's desktop team icons or mobile team selectors are available, with a team list open or closed
>
> **When** FACEIT confirms a terminal outcome for that match, including through an authenticated, valid terminal notification identifying that match
>
> **Then** the extension clears the match, hides both desktop team icons, removes the mobile team selectors, and closes any open team panel or mobile player list for existing and newly joining viewers. A valid authenticated terminal notification for that match is sufficient for clearing it even if a subsequent details retrieval fails. Viewers no longer see nicknames from the ended match.
— `spec.md §5, AC-06, verbatim` · full text: [spec.md](../spec.md)

### AC-08 — cross-context

> **Given** a Broadcaster's channel link refers to a profile with a current match
>
> **When** the Broadcaster replaces or unlinks the saved profile
>
> **Then** viewers of that channel stop receiving the prior profile's roster and any open desktop or mobile list showing it is cleared, including after subsequent notifications for the old profile. If the new linked profile has a known current match, its desktop team icons and mobile team selectors become available with their lists closed. Other channels linked to either profile retain their own associations.
— `spec.md §5, AC-08, verbatim` · full text: [spec.md](../spec.md)

### AC-11 — domain invariant

> **Given** a discovered match has missing nicknames, duplicate player identities, incorrect team sizes, or does not contain the linked FACEIT Player ID
>
> **When** the match details are evaluated for display in the channel
>
> **Then** no desktop team icons or panels and no mobile team selectors or player lists for that match are available in that channel until the two teams and membership are confirmed. A newer trustworthy successful response that contradicts the previously confirmed roster by reporting invalid team sizes, duplicate or missing player identities, missing or empty nicknames, or absence of the linked player invalidates that roster for the affected channel immediately. This authoritative contradiction is distinct from an unsuccessful or untrusted retrieval in AC-12b. Hide its desktop and mobile roster controls and lists until eligible details are confirmed again. Viewers see no fabricated or partial player list.
— `spec.md §5, AC-11, verbatim` · full text: [spec.md](../spec.md)

### AC-12 — error

> **Given** the channel is unconfigured, a match has not been confirmed, or required match information cannot currently be obtained
>
> **When** a Viewer accesses the roster overlay
>
> **Then** the desktop team icons and panels are hidden if there is no eligible confirmed roster, leaving the video unobstructed. The desktop compact failure status is revealed when the Viewer highlights the extension in the Twitch player menu and disappears when the native highlight ends. In the opened mobile extension, team selectors and player lists are unavailable if there is no eligible roster, and the normal no-match state is distinguishable from temporary retrieval failure. Closing the mobile extension leaves the stream unobstructed. A confirmed terminal outcome or link change always removes the now-ineligible roster.
— `spec.md §5, AC-12, verbatim` · full text: [spec.md](../spec.md)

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

- [ ] Implement an indexed one-statement join or explicitly begun consistent read transaction using verified channel key, effective link, latest match/high-water, linked membership, roster validity and freshness. Reuse channel mapping without writes or per-channel copies.
- [ ] Project available, temporarily_unavailable positive grace, or hidden unconfigured/no_match/preparing/invalid_roster/temporarily_unavailable states. Determine pending/failure only from current linked-player verified hints or safe provider-wide status, never disclose unrelated match IDs.
- [ ] Validate exact two ordered teams/five unique names and correct linked identity before serialization. Compute remaining grace at read boundary, no rows at expiry or startup guard. Never call FACEIT from read path.
- [ ] Test shared-player channels, different links, unlink/replace, invalid membership or terminal, old high-water, pending hints, generic unavailability, exact deadline, restart guard and no partial/foreign roster data.

## Edge cases

| Case | Behaviour |
|---|---|
| No channel link | Confirmed unconfigured with no roster. |
| Two channels same or different linked participants | Shared canonical order, own highlight, unrelated channel unaffected. |
| Current saved link changes or latest becomes ineligible | Clear old roster immediately on next read. |
| Grace exact boundary | Roster excluded at first_failure+60 seconds. |

## Definition of Done

- [ ] Consistent real-SQLite snapshot tests pass for every state, channel isolation, current-link change, exact grace and no provider traffic.
- [ ] Focused tests for the task's normal entry point or unit boundary are passing.
- [ ] All relevant inlined hard rules are respected.
- [ ] Applicable repository build, lint and test gates are green.
