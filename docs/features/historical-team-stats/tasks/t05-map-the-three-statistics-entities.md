---
id: "T5"
title: "Map the three statistics entities"
layer: "infra"
deps: ["T2"]
blocks: ["T7","T8"]
acs: ["AC-06","AC-06b"]
files_hint: ["backend/app/statistics/models.py","backend/app/matches/models.py","backend/tests/test_stats_models.py","backend/migrations/env.py"]
owner: "Backend Lead"
estimate: "4h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T5 — Map the three statistics entities

## Place in the sequence

- **Blocked by:** T2 — Promote statistics migrations
- **Blocks:** T7 — Freeze lineups and reconcile channel links · T8 — Persist claims and publish both teams atomically
- **Wave:** 2 · Start after the required inputs are verified.
- **Lane:** Serialize overlapping edits with T2.

## Why (user story)

> **As a** Broadcaster
> **I want** the cards to follow my linked profile's last confirmed match automatically
> **So that** viewers can inspect the confirmed lineup until a new game starts.
>
> — `spec.md §4, US-05, verbatim` · [Full text](../spec.md)

Register SQLAlchemy mappings with existing metadata and ensure Alembic sees the same tables.

## Inlined context

> Existing SQLite plus match-scoped jobs and snapshots.
>
> — `sad.md §5, Store, abridged` · [Full text](../sad.md)

> Key work by match, gameplay start and player ID. Use a claim generation to reject obsolete work. Preserve the first confirmed lineup.
>
> — `sad.md §8, Identity, verbatim` · [Full text](../sad.md)

> Note over S,D: persists the confirmed generation and missing player work
>
> — `sad.md §6, US-05, runtime, abridged` · [Full text](../sad.md)

> Reuse SQLite to retain progress and deduplicate work across viewers and restarts. Publish a frozen ten-player snapshot only after all outcomes are final.
>
> — `adr/0003-persist-match-scoped-statistics.md §Decision outcome, 0003, verbatim` · [Full text](../adr/0003-persist-match-scoped-statistics.md)

> The EBS stores one aggregate per match in SQLite. Times with the `_ms` suffix use UTC milliseconds since the Unix epoch. Application code validates JSON stored as TEXT. Enable `foreign_keys` to enforce references.
>
> — `data-model.md §Entities, SQLite conventions, verbatim` · [Full text](../data-model.md)

If a slice conflicts with the implementation, consult its linked source before proceeding.

## Data delta

Map the new tables without changing the schema.

> match_stats_snapshots
> `faceit_match_id` TEXT NOT NULL PRIMARY KEY · `generation` INTEGER NOT NULL · `gameplay_started_at` INTEGER NULL · `map_pool_version` TEXT NULL · `map_pool` TEXT NULL · `team_names` TEXT NULL · `published_at_ms` INTEGER NULL
> `FOREIGN KEY (faceit_match_id) REFERENCES matches (faceit_match_id)`
> match_stats_snapshots PK   faceit_match_id
>
> — `data-model.md §Entities and §Indexes, match_stats_snapshots, abridged` · [Full text](../data-model.md)

> match_stats_players
> `faceit_match_id` TEXT NOT NULL · `faceit_player_id` TEXT NOT NULL · `team_position` INTEGER NULL · `player_position` INTEGER NULL · `nickname` TEXT NOT NULL · `avatar_url` TEXT NULL · `country` TEXT NULL · `elo` INTEGER NULL · `skill_level` INTEGER NULL · `work_state` TEXT NOT NULL · `attempt_count` INTEGER NOT NULL · `next_due_at_ms` INTEGER NULL · `claim_token` TEXT NULL · `claim_until_ms` INTEGER NULL · `progress` TEXT NULL · `outcome` TEXT NULL
> `PRIMARY KEY (faceit_match_id, faceit_player_id)` · `UNIQUE (faceit_match_id, team_position, player_position)` · `FOREIGN KEY (faceit_match_id) REFERENCES match_stats_snapshots (faceit_match_id)`
> match_stats_players PK   faceit_match_id, faceit_player_id
> match_stats_players UNIQUE   faceit_match_id, team_position, player_position
> ix_match_stats_players_due   work_state, next_due_at_ms, faceit_match_id, faceit_player_id
> ix_match_stats_players_lease   claim_until_ms
>
> — `data-model.md §Entities and §Indexes, match_stats_players, abridged` · [Full text](../data-model.md)

> channel_stats_publications
> `twitch_channel_id` TEXT NOT NULL PRIMARY KEY · `faceit_player_id` TEXT NOT NULL · `link_token` TEXT NOT NULL · `faceit_match_id` TEXT NOT NULL
> `FOREIGN KEY (twitch_channel_id) REFERENCES channel_links (twitch_channel_id)` · `FOREIGN KEY (faceit_match_id, faceit_player_id) REFERENCES match_stats_players (faceit_match_id, faceit_player_id)`
> channel_stats_publications PK   twitch_channel_id
> ix_channel_stats_publications_player   faceit_match_id, faceit_player_id
>
> — `data-model.md §Entities and §Indexes, channel_stats_publications, abridged` · [Full text](../data-model.md)

## API contract

Internal — no API surface.

## Acceptance criteria

### AC-06 — Match changes

> After a confirmed match ends or is cancelled, all authorized viewers, including new arrivals, can still open either team from the last published snapshot. A room announcement alone does not replace it. When FACEIT confirms a new ongoing match with a complete roster, close the old panel, clear the selection and discard late data. Show loading until both new teams are ready, then offer both for a fresh selection. A link change clears the previous profile immediately.
>
> — `spec.md §5, AC-06, verbatim` · [Full text](../spec.md)

### AC-06b — Frozen lineup

> Freeze the original ten identities and team order at the first complete gameplay confirmation. Departures, returns and substitutions within that match leave the snapshot unchanged. Prepare history in advance when a candidate roster is known. Reconcile it with the confirmed lineup and match start before publishing. If collection fails permanently for a field, publish — for it alongside verified values.
>
> — `spec.md §5, AC-06b, verbatim` · [Full text](../spec.md)

## Checklist

- [ ] Add a failing regression case in `backend/tests/test_stats_models.py`.
- [ ] Register SQLAlchemy mappings with existing metadata and ensure Alembic sees the same tables. Match the staged keys, nullable fields and indexes. `backend/app/statistics/models.py`, `backend/app/matches/models.py`, `backend/migrations/env.py`.
- [ ] Run the affected pytest suite and Ruff checks.

## Edge cases

| Case | Behaviour |
|---|---|
| Duplicate membership | A duplicate player or a pointer to a foreign roster member violates a constraint. |

## Definition of Done

- [ ] Mapping tests verify metadata parity, candidate null positions, unique frozen slots and valid channel membership.
- [ ] Run the affected pytest suite and Ruff checks. Verify the inlined constraints.
