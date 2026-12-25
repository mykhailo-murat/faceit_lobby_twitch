---
id: "T2"
title: "Map canonical match, selection and durable work ORM entities"
layer: "infra"
deps: ["T1"]
blocks: ["T6", "T7", "T11"]
acs: ["AC-01", "AC-07b", "AC-11", "AC-13"]
files_hint: ["backend/app/matches/models.py", "backend/migrations/env.py", "backend/tests/test_match_models.py"]
owner: "Backend Lead"
estimate: "5h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T2 — Map canonical match, selection and durable work ORM entities

## Place in the sequence

- **Blocked by:** T1 — Promote staged match migrations and enable SQLite FK enforcement.
- **Blocks:** T6 — Atomically persist event receipt, candidate work and terminal disposition, T7 — Claim due match work and recover abandoned generations, T11 — Resolve current channel roster in one authorized consistent snapshot.
- **Wave:** 2 (dependency depth, shared-file lanes serialize overlapping changes).
- **Lane:** `backend/migrations/env.py` with T1.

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

Expose the new seven tables through the existing shared Base so repository operations use the same durable identity and ordering constraints.

## Inlined context

> The approach is to discover matches automatically from verified FACEIT match lifecycle notifications, associate a confirmed match with the channel link by FACEIT Player ID, and make the two complete teams accessible in the Twitch player from game start until match completion or cancellation. The desktop view contains a left and a right team icon. Hovering an icon reveals its team panel from the corresponding edge. The mobile Twitch extension view offers two team selectors that reveal the five corresponding players on tap. Viewers share the match data for a channel and interact independently on either surface.
— `spec.md §1, committed approach, abridged` · full text: [spec.md](../spec.md)

> app/matches/                        Router plus match intake, eligibility/selection service, read model and due work
> models.py / repository.py         Planned canonical match, player selection, event receipt and work persistence
> migrations/versions/                New migration after existing 0002_channel_links; env imports match metadata
— `sad.md §5, module boundary and collaborators, abridged` · full text: [sad.md](../sad.md)

> | Roster accuracy and isolation | 100% of the planned acceptance cases satisfy roster eligibility, channel isolation and terminal-state invariants | Assert two groups of five distinct player identities, FACEIT team order, linked-player highlight, correct channel, and no resurrection of ended matches |
— `spec.md §6, relevant measured quality targets, abridged` · full text: [spec.md](../spec.md)

> S->>D: Read channel link, player selection, canonical match, membership and freshness in one snapshot
> Note over S,D: Read each channel through its own current link, including multiple links to one player. Channels of unrelated players remain unaffected and viewer reads never initiate provider verification
— `sad.md §6, US-03/07 — Read the authorized current snapshot, abridged` · full text: [sad.md](../sad.md)

> Note over S,D: persists match, ordered teams, memberships and player selection high-water
> Note over S,D: persists event receipt and per-match due work
— `sad.md §6, US-01 — Discover and verify a known match, abridged` · full text: [sad.md](../sad.md)

> **Chosen:** Option 1, confirmed by the project owner. Use the existing SQLite database and shared transaction factory. Model canonical match state, accepted normalized receipts/due verification work, ordered match teams and player membership, and per-player latest-confirmed match/start high-water state. The detailed tables, constraints and migrations belong to data-model. Store two explicit source team positions (observed `faction1` and `faction2`) and ten unique Player IDs / nonempty nicknames from complete eligible match details. Match eligibility includes confirmed `ONGOING` gameplay, reliable positive start time, valid CS2 matchmaking scope, expected match ID and valid two-team structure. The linked Player ID must occur in the selected roster. Preserve source group and player ordering rather than deriving it from nickname or in-game side.
— `adr/0004-store-canonical-match-and-player-selection-state.md §Decision outcome, ADR 0004, abridged` · full text: [0004-store-canonical-match-and-player-selection-state.md](../adr/0004-store-canonical-match-and-player-selection-state.md)

> Transactionally persist normalized accepted notification and create/coalesce durable verification work keyed by match ID before acknowledging. For authenticated terminal types `match_status_finished`, `match_status_cancelled` and `match_status_aborted`, atomically mark that match terminal and invalidate active visibility and pending verification before success. A terminal notification alone suffices for that match. A nonterminal notification never overrides terminal state. Store only fields necessary for event identity, lifecycle, timing and work; avoid storing raw webhook bodies or credentials. Acknowledge committed duplicates; on failed/unknown commit return a retriable failure, since a repeated delivery cannot corrupt state. Do not assume FACEIT will retry after any particular response.
— `adr/0003-persist-notifications-before-acknowledging-delivery.md §Decision outcome, ADR 0003, abridged` · full text: [0003-persist-notifications-before-acknowledging-delivery.md](../adr/0003-persist-notifications-before-acknowledging-delivery.md)

> | Single-worker SQLite contention or overdue due work | Medium | Short transactions, bounded claim work, durable file and migration/backup exercises. Monitor SQLite busy and due-work lag. Multiple replicas require a shared claim and quota topology and a database capacity decision before scale. | Tech Lead |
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
| `match_event_receipts` | `event_key` TEXT (PK, NOT NULL); `faceit_match_id` TEXT (NOT NULL, FK → `matches(faceit_match_id)`); `event_type` TEXT (NOT NULL); `source_event_id` TEXT (nullable); `source_timestamp_ms` INTEGER (nullable); `received_at_ms` INTEGER (NOT NULL) |
| `match_verification_work` | `faceit_match_id` TEXT (PK, NOT NULL, FK → `matches(faceit_match_id)`); `work_state` TEXT (NOT NULL); `generation` INTEGER (NOT NULL); `claimed_generation` INTEGER (nullable); `observation_started_at_ms` INTEGER (nullable); `next_due_at_ms` INTEGER (nullable); `consecutive_failures` INTEGER (NOT NULL); `last_outcome` TEXT (NOT NULL) |
| `match_candidate_players` | `faceit_match_id` TEXT (PK part, NOT NULL, FK → `matches(faceit_match_id)`); `faceit_player_id` TEXT (PK part, NOT NULL) |
— `data-model.md §Entities, matches, match_teams, match_roster_players, player_match_selections, match_event_receipts, match_verification_work, match_candidate_players, abridged` · full text: [data-model.md](../data-model.md)

> | `matches` PK | `faceit_match_id` | US-01/05/07 match lookup on notification/terminal, completion and selected roster snapshot. |
> | `match_teams` PK | `faceit_match_id, team_position` | US-02/03 roster in source order, team lookup and FK parent index; match cleanup / replacement. |
> | `match_roster_players` PK | `faceit_match_id, faceit_player_id` | US-03/07 linked player membership check and distinct players within match; AC-11/13. |
> | `match_roster_players` UNIQUE | `faceit_match_id, team_position, player_position` | US-02/03 ordered team members, unique positions, team composite FK indexed. |
> | `player_match_selections` PK | `faceit_player_id` | US-01/03/05/07 lookup and conditional high-water upsert for each player. |
> | `ix_player_match_selections_latest_match` | `latest_faceit_match_id` | US-05/07 check whether any player still references a match for active verification and FK index. |
> | `match_event_receipts` PK | `event_key` | US-01/05/07 deterministic deduplication and retry after ambiguous commit. |
> | `ix_match_event_receipts_match_source_time` | `faceit_match_id, source_timestamp_ms` | US-01/05 check prior source timestamp for distinct later event and scan receipts of the identified match; FK index. |
> | `match_verification_work` PK | `faceit_match_id` | US-01/05/07 coalesce per match, lookup claim, conditionally complete, fence or stop; match FK. |
> | `ix_match_verification_work_due` | `work_state, claimed_generation, next_due_at_ms, faceit_match_id` | US-01/07 select unclaimed scheduled work due by current time in deterministic order. |
> | `match_candidate_players` PK | `faceit_match_id, faceit_player_id` | US-01/07 unique hints, clear/reconcile all hints for a match; match FK. |
> | `ix_match_candidate_players_player` | `faceit_player_id, faceit_match_id` | US-03/07 lookup relevant pending or failed candidates by current linked player. |
— `data-model.md §Indexes, matching query/index rules, abridged` · full text: [data-model.md](../data-model.md)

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

### AC-13 — cross-context

> **Given** a FACEIT profile is linked to multiple Twitch channels or separate profiles are linked to different channels
>
> **When** an eligible match is discovered or ends for a linked FACEIT Player ID
>
> **Then** every channel currently linked to a participant in that match receives its corresponding current match state, while channels linked to non-participants are unaffected. Every channel uses the same FACEIT team order for a given match and highlights its own linked player.
— `spec.md §5, AC-13, verbatim` · full text: [spec.md](../spec.md)

## Checklist

- [ ] Define SQLAlchemy 2 typed mapped entities in backend/app/matches/models.py matching all staged column names, TEXT/INTEGER types, explicit nullable flags, natural/composite PKs, FK and unique/index definitions. Avoid synthetic UUIDs and channel table changes.
- [ ] Register match metadata in backend/migrations/env.py without circular imports and preserve existing ChannelLink registration.
- [ ] Add backend/tests/test_match_models.py comparing mapped metadata with actual promoted schema, including composite member-team FK, high-water FK to match (not roster member), receipt key and due/hint indexes.

## Edge cases

| Case | Behaviour |
|---|---|
| Member removed from current roster | Latest player selection remains valid as a durable reference to match high-water. |
| Multiple channel links to same player | No additional uniqueness or FK on channel_links. |
| Nullable state fields | Nullable start, claim, grace/terminal and team name match the agreed DDL. |

## Definition of Done

- [ ] ORM-to-live-SQLite metadata parity tests pass for all seven tables and named/implicit constraints, while ChannelLink mapping remains compatible.
- [ ] Focused tests for the task's normal entry point or unit boundary are passing.
- [ ] All relevant inlined hard rules are respected.
- [ ] Applicable repository build, lint and test gates are green.
