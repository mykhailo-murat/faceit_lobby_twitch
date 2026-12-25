---
id: "T1"
title: "Promote staged match migrations and enable SQLite FK enforcement"
layer: "migration"
deps: []
blocks: ["T2"]
acs: ["AC-01", "AC-06", "AC-07"]
files_hint: ["docs/features/match-roster-overlay/migrations/01_create_canonical_matches.up.sql", "docs/features/match-roster-overlay/migrations/01_create_canonical_matches.down.sql", "docs/features/match-roster-overlay/migrations/02_create_player_match_selections.up.sql", "docs/features/match-roster-overlay/migrations/02_create_player_match_selections.down.sql", "docs/features/match-roster-overlay/migrations/03_create_match_intake_work.up.sql", "docs/features/match-roster-overlay/migrations/03_create_match_intake_work.down.sql", "backend/app/db.py", "backend/app/main.py", "backend/migrations/env.py", "backend/tests/test_migrations.py"]
owner: "Backend Lead"
estimate: "8h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T1 — Promote staged match migrations and enable SQLite FK enforcement

## Place in the sequence

- **Blocked by:** —.
- **Blocks:** T2 — Map canonical match, selection and durable work ORM entities.
- **Wave:** 1 (dependency depth, shared-file lanes serialize overlapping changes).
- **Lane:** `backend/app/main.py` with T10, T13; `backend/migrations/env.py` with T2.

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

Install the reversible durable schema for known matches, selections and intake without changing saved channel associations.

## Inlined context

> The approach is to discover matches automatically from verified FACEIT match lifecycle notifications, associate a confirmed match with the channel link by FACEIT Player ID, and make the two complete teams accessible in the Twitch player from game start until match completion or cancellation. The desktop view contains a left and a right team icon. Hovering an icon reveals its team panel from the corresponding edge. The mobile Twitch extension view offers two team selectors that reveal the five corresponding players on tap. Viewers share the match data for a channel and interact independently on either surface.
— `spec.md §1, committed approach, abridged` · full text: [spec.md](../spec.md)

> app/db.py                           Shared Base, session and SQLite configuration
> migrations/versions/                New migration after existing 0002_channel_links; env imports match metadata
— `sad.md §5, module boundary and collaborators, abridged` · full text: [sad.md](../sad.md)

> | Roster accuracy and isolation | 100% of the planned acceptance cases satisfy roster eligibility, channel isolation and terminal-state invariants | Assert two groups of five distinct player identities, FACEIT team order, linked-player highlight, correct channel, and no resurrection of ended matches |
— `spec.md §6, relevant measured quality targets, abridged` · full text: [spec.md](../spec.md)

> S->>D: Atomically record receipt and coalesce due work
> Note over S,D: persists match, ordered teams, memberships and player selection high-water
— `sad.md §6, US-01 — Discover and verify a known match, abridged` · full text: [sad.md](../sad.md)

> S->>D: Atomically record receipt, terminal tombstone and cancel due work
> Note over S,D: persists receipt, terminal lifecycle and affected selection invalidation retaining high-water
— `sad.md §6, US-05 — Apply terminal outcomes and newer-match precedence, abridged` · full text: [sad.md](../sad.md)

> Transactionally persist normalized accepted notification and create/coalesce durable verification work keyed by match ID before acknowledging. For authenticated terminal types `match_status_finished`, `match_status_cancelled` and `match_status_aborted`, atomically mark that match terminal and invalidate active visibility and pending verification before success. A terminal notification alone suffices for that match. A nonterminal notification never overrides terminal state. Store only fields necessary for event identity, lifecycle, timing and work; avoid storing raw webhook bodies or credentials. Acknowledge committed duplicates; on failed/unknown commit return a retriable failure, since a repeated delivery cannot corrupt state. Do not assume FACEIT will retry after any particular response.
— `adr/0003-persist-notifications-before-acknowledging-delivery.md §Decision outcome, ADR 0003, abridged` · full text: [0003-persist-notifications-before-acknowledging-delivery.md](../adr/0003-persist-notifications-before-acknowledging-delivery.md)

> **Chosen:** Option 1, confirmed by the project owner. Use the existing SQLite database and shared transaction factory. Model canonical match state, accepted normalized receipts/due verification work, ordered match teams and player membership, and per-player latest-confirmed match/start high-water state. The detailed tables, constraints and migrations belong to data-model. Store two explicit source team positions (observed `faction1` and `faction2`) and ten unique Player IDs / nonempty nicknames from complete eligible match details. Match eligibility includes confirmed `ONGOING` gameplay, reliable positive start time, valid CS2 matchmaking scope, expected match ID and valid two-team structure. The linked Player ID must occur in the selected roster. Preserve source group and player ordering rather than deriving it from nickname or in-game side.
— `adr/0004-store-canonical-match-and-player-selection-state.md §Decision outcome, ADR 0004, abridged` · full text: [0004-store-canonical-match-and-player-selection-state.md](../adr/0004-store-canonical-match-and-player-selection-state.md)

> | Single-worker SQLite contention or overdue due work | Medium | Short transactions, bounded claim work, durable file and migration/backup exercises. Monitor SQLite busy and due-work lag. Multiple replicas require a shared claim and quota topology and a database capacity decision before scale. | Tech Lead |
— `sad.md §11, risk/mitigation hard rules, abridged` · full text: [sad.md](../sad.md)

**Fallback:** If an inlined slice is insufficient, ambiguous or contradicts the current code, read the full named artifact. The upstream text and verified repository behavior are authoritative. Do not invent missing requirements.

## Data delta

Promote the three staged migration pairs below in feature-local order. The existing channel table is kept intact.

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


**Staged migration pairs (promote at implementation using the actual live head):**
- [01_create_canonical_matches.up.sql](../migrations/01_create_canonical_matches.up.sql) and [rollback](../migrations/01_create_canonical_matches.down.sql)
- [02_create_player_match_selections.up.sql](../migrations/02_create_player_match_selections.up.sql) and [rollback](../migrations/02_create_player_match_selections.down.sql)
- [03_create_match_intake_work.up.sql](../migrations/03_create_match_intake_work.up.sql) and [rollback](../migrations/03_create_match_intake_work.down.sql)
— `data-model.md §Staged migrations, three ordered pairs, abridged` · full text: [data-model.md](../data-model.md)
> Promote these feature-local ordinal pairs in order into equivalent Alembic Python revisions under `backend/migrations/versions/`; assign actual revision IDs at implementation based on then-current head. Roll back in reverse order. No existing application table is altered or backfilled. Downgrade removes new match data including high-water and terminal tombstones while retaining existing channel links. Before applying the new revisions, arrange a shared SQLite connect hook enabling `PRAGMA foreign_keys=ON` for every application and online Alembic connection, and register the matches ORM mappings with the existing shared Base metadata. Verify the resulting FK pragma and schema/mapping parity in the migration cycle. This enforcement requirement is a consequence of the new declared relational FKs; it does not alter the channel-link schema.
— `data-model.md §Staged migrations, FK enforcement and metadata, abridged` · full text: [data-model.md](../data-model.md)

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

## Checklist

- [ ] Inspect the actual Alembic head. Promote all three staged up/down pairs in ordinal order to conventional Python revisions, assigning the real revision IDs at implementation. Use staged DDL semantics and reverse dependency order on downgrade.
- [ ] Add shared SQLite per-connection FK enforcement in backend/app/db.py and register it before first connection in app/main.py and migrations/env.py. Preserve existing channel schema, session behavior and offline migration support.
- [ ] Keep this first promotion explicit DDL and schema checks only. T2 registers the planned ORM metadata before any repository tasks consume the new tables and before deployment.
- [ ] Extend backend/tests/test_migrations.py to verify 0002→new head→0002→reapply with four retained channel-link fields, declared PK/UNIQUE/FK constraints, index prefixes, non-nullability and PRAGMA foreign_keys=ON. Use temporary SQLite only.

## Edge cases

| Case | Behaviour |
|---|---|
| Previously populated 0002 | Upgrade and rollback retain all channel-link records. |
| Duplicate member / position or orphan FK | New schema rejects invalid write with FK enforcement enabled. |
| Migration rollback/reapply | Children and indexes are dropped in reverse order and feature data is removed without deleting links. |

## Definition of Done

- [ ] Disposable SQLite migration cycle tests prove exact staged schema, all FK/index constraints, per-connection enforcement and retained 0002 links.
- [ ] Focused tests for the task's normal entry point or unit boundary are passing.
- [ ] All relevant inlined hard rules are respected.
- [ ] Applicable repository build, lint and test gates are green.
