---
id: "T7"
title: "Freeze lineups and reconcile channel links"
layer: "infra"
deps: ["T4","T5"]
blocks: ["T9"]
acs: ["AC-06","AC-06b","AC-10"]
files_hint: ["backend/app/statistics/lineup.py","backend/app/matches/verification_repository.py","backend/app/matches/intake_repository.py","backend/app/channels/repository.py","backend/tests/test_stats_lineup.py","backend/app/channels/service.py"]
owner: "Backend Lead"
estimate: "8h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T7 — Freeze lineups and reconcile channel links

## Place in the sequence

- **Blocked by:** T4 — Aggregate map activity and lifetime totals · T5 — Map the three statistics entities
- **Blocks:** T9 — Collect player history with bounded retries
- **Wave:** 3 · Start after the required inputs are verified.
- **Lane:** Own lane.

## Why (user story)

> **As a** Broadcaster
> **I want** the cards to follow my linked profile's last confirmed match automatically
> **So that** viewers can inspect the confirmed lineup until a new game starts.
>
> — `spec.md §4, US-05, verbatim` · [Full text](../spec.md)

Stage candidates and freeze the first complete confirmation in the match transaction.

## Inlined context

> Existing SQLite plus match-scoped jobs and snapshots.
>
> — `sad.md §5, Store, abridged` · [Full text](../sad.md)

> Key work by match, gameplay start and player ID. Use a claim generation to reject obsolete work. Preserve the first confirmed lineup.
>
> — `sad.md §8, Identity, verbatim` · [Full text](../sad.md)

> S->>D: Freeze the lineup, start time and map version and retire the prior publication
>
> — `sad.md §6, US-05, runtime, abridged` · [Full text](../sad.md)

> Reuse SQLite to retain progress and deduplicate work across viewers and restarts. Publish a frozen ten-player snapshot only after all outcomes are final.
>
> — `adr/0003-persist-match-scoped-statistics.md §Decision outcome, 0003, verbatim` · [Full text](../adr/0003-persist-match-scoped-statistics.md)

> Freeze the first confirmed lineup and keep the last published snapshot through substitution, cancellation and completion. Clear on new confirmation, link or access change. Show match-level loading during preparation.
>
> — `adr/0008-publish-a-frozen-match-snapshot.md §Decision outcome, 0008, verbatim` · [Full text](../adr/0008-publish-a-frozen-match-snapshot.md)

If a slice conflicts with the implementation, consult its linked source before proceeding.

## Data delta

Use the staged schema without additional DDL.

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

### AC-10 — Viewer authorization

> A viewer can inspect the current team's statistics only within the authorized channel. Selecting a team cannot change the broadcaster's linked profile or the shared match. On access expiry or channel change, immediately close the panel, clear its selection and discard late results from the previous access context.
>
> — `spec.md §5, AC-10, verbatim` · [Full text](../spec.md)

## Checklist

- [ ] Add a failing regression case in `backend/tests/test_stats_lineup.py`.
- [ ] Stage candidates and freeze the first complete confirmation in the match transaction. Reconcile candidates, rotate channel tokens, remove stale pointers on relink and clean up unreferenced work. Keep the snapshot after completion and cancellation and reject late changes to the frozen order. `backend/app/statistics/lineup.py`, `backend/app/matches/verification_repository.py`, `backend/app/matches/intake_repository.py`, `backend/app/channels/repository.py`, `backend/app/channels/service.py`.
- [ ] Run the affected pytest suite and Ruff checks.

## Edge cases

| Case | Behaviour |
|---|---|
| Candidate or relink | A new candidate leaves the previous publication intact. A changed link cannot expose the previous profile. |

## Definition of Done

- [ ] Repository tests cover repeated events, substitutions, cancellation, relinking to the same player and two channels sharing a snapshot.
- [ ] Run the affected pytest suite and Ruff checks. Verify the inlined constraints.
