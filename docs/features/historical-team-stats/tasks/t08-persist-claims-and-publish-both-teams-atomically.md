---
id: "T8"
title: "Persist claims and publish both teams atomically"
layer: "infra"
deps: ["T5"]
blocks: ["T9"]
acs: ["AC-01","AC-06b","AC-08"]
files_hint: ["backend/app/statistics/work.py","backend/tests/test_stats_work.py"]
owner: "Backend Lead"
estimate: "7h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T8 — Persist claims and publish both teams atomically

## Place in the sequence

- **Blocked by:** T5 — Map the three statistics entities
- **Blocks:** T9 — Collect player history with bounded retries
- **Wave:** 3 · Start after the required inputs are verified.
- **Lane:** Own lane.

## Why (user story)

> **As a** Broadcaster
> **I want** the cards to follow my linked profile's last confirmed match automatically
> **So that** viewers can inspect the confirmed lineup until a new game starts.
>
> — `spec.md §4, US-05, verbatim` · [Full text](../spec.md)

Claim due work with a unique token and lease.

## Inlined context

> Existing SQLite plus match-scoped jobs and snapshots.
>
> — `sad.md §5, Store, abridged` · [Full text](../sad.md)

> Key work by match, gameplay start and player ID. Use a claim generation to reject obsolete work. Preserve the first confirmed lineup.
>
> — `sad.md §8, Identity, verbatim` · [Full text](../sad.md)

> On first complete gameplay confirmation, atomically bind the frozen lineup, gameplay start and map version. Retire the previous publication and expose loading. Revalidate staged records against the confirmed identities and cutoffs. Never publish a candidate before confirmation. Settle bounded failures as unavailable. Publish both teams in one transaction when all ten outcomes are final. Deduplicate by match and player. Use the stored gameplay start for both windows. A confirmed short history can be summarized. Interrupted pagination cannot establish a short history or an unplayed map. Keep verified fields, distinguish pending work from terminal unavailability and never substitute older matches for missing values. Departures, returns, substitutions, cancellation and completion leave the frozen snapshot unchanged. New arrivals can read it. New confirmation or a changed link invalidates the old snapshot and outstanding work.
>
> — `sad.md §6, US-05, runtime, abridged` · [Full text](../sad.md)

> Reuse SQLite to retain progress and deduplicate work across viewers and restarts. Publish a frozen ten-player snapshot only after all outcomes are final.
>
> — `adr/0003-persist-match-scoped-statistics.md §Decision outcome, 0003, verbatim` · [Full text](../adr/0003-persist-match-scoped-statistics.md)

> Freeze the first confirmed lineup and keep the last published snapshot through substitution, cancellation and completion. Clear on new confirmation, link or access change. Show match-level loading during preparation.
>
> — `adr/0008-publish-a-frozen-match-snapshot.md §Decision outcome, 0008, verbatim` · [Full text](../adr/0008-publish-a-frozen-match-snapshot.md)

> The work key comprises the match, frozen start and player. Before confirmation, use the candidate generation. The scheduler prioritizes match verification. Claiming due work atomically sets the row to `claimed`, increments the attempt counter and starts a 60-second lease. The FACEIT request runs outside the transaction with a timeout of up to 15 seconds. Writing the result requires a valid lease and matching token, generation, start and state. After restart, an expired lease counts as a failed attempt.
>
> Allow three attempts per step with delays of 5 and 30 seconds. Honor any longer shared provider cooldown. After a successful step, save the checkpoint and reset the counter for the next step. A permanent failure or exhausted budget sets the row to `dead_letter` and preserves verified fields. Both terminal states require an outcome. Clear the lease, due time and intermediate data.
>
> — `data-model.md §Work and recovery, claims and retries, verbatim` · [Full text](../data-model.md)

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

## API contract

Internal — no API surface.

## Acceptance criteria

### AC-01 — Desktop team comparison

> Given a confirmed five-player team and complete history, when a viewer hovers over its team icon, the panel shows all five cards in roster order. Each card shows the avatar, country flag, nickname, Elo, skill level, linked-player indicator where applicable, five recent results, a map breakdown and a separate statistics strip. The Last 30 days section lists the full FACEIT CS2 matchmaking pool fixed at match start, using a common window from exactly 30 days before the current match start through that start, including both boundaries. Each entry shows its short name, the number of completed matches on that map and their average FACEIT Rating, for example DUS 16 1,66. A map with no matches shows 0 and —. The strip labels the Last 30 matches and displays Wins, Rating, Swing, K/D/A, K/D, K/R and ADR in that order. The combined account-wide CS2 and CS:GO match count appears beside the strip as Matches. If the CS:GO count cannot be verified, show the verified lifetime CS2 count as Matches (CS2). If neither the combined count nor the CS2 count is verified, show —. All values are visible without hovering over individual players. Both teams become selectable together only after all ten cards have reached a final outcome. Until then show a match-level loading status without team cards.
>
> — `spec.md §5, AC-01, verbatim` · [Full text](../spec.md)

### AC-06b — Frozen lineup

> Freeze the original ten identities and team order at the first complete gameplay confirmation. Departures, returns and substitutions within that match leave the snapshot unchanged. Prepare history in advance when a candidate roster is known. Reconcile it with the confirmed lineup and match start before publishing. If collection fails permanently for a field, publish — for it alongside verified values.
>
> — `spec.md §5, AC-06b, verbatim` · [Full text](../spec.md)

### AC-08 — Missing history error

> When one player has no history or a lookup fails, all five names remain visible. Other players retain their available figures. Keep unavailable fields visible as — and display measured zeros as zero. Missing records never expand the recent summary beyond the latest 30 matches. An unknown map count displays —, while a confirmed absence of matches displays 0. Give every contributing match equal weight. Average per-match K/D, K/R, ADR, K/D/A components, Rating and Swing. Wins is the share of wins among known outcomes. For a verified match window with missing individual values, calculate each aggregate from the matches with the required data and show its contributing match count. If none contribute, show —. For example, 16 matches on Dust II with 14 ratings produce a map count of 16 and an average based on 14 ratings.
>
> — `spec.md §5, AC-08, verbatim` · [Full text](../spec.md)

## Checklist

- [ ] Add a failing regression case in `backend/tests/test_stats_work.py`.
- [ ] Claim due work with a unique token and lease. Persist checkpoints, terminal outcomes and retry times. Publish once only after verifying both complete teams. `backend/app/statistics/work.py`.
- [ ] Run the affected pytest suite and Ruff checks.

## Edge cases

| Case | Behaviour |
|---|---|
| Obsolete claim | An obsolete generation cannot overwrite a newer result. A dead-letter card counts as final. |

## Definition of Done

- [ ] SQLite tests reject stale claims, recover expired leases and prove that nine outcomes stay hidden while the tenth publishes both teams.
- [ ] Run the affected pytest suite and Ruff checks. Verify the inlined constraints.
