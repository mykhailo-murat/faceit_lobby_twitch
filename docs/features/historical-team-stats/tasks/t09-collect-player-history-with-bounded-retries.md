---
id: "T9"
title: "Collect player history with bounded retries"
layer: "app"
deps: ["T3","T4","T6","T7","T8"]
blocks: ["T10"]
acs: ["AC-02","AC-06b","AC-07","AC-08","AC-11"]
files_hint: ["backend/app/statistics/worker.py","backend/tests/test_stats_worker.py"]
owner: "Backend Lead"
estimate: "8h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T9 — Collect player history with bounded retries

## Place in the sequence

- **Blocked by:** T3 — Compute recent history and contributor counts · T4 — Aggregate map activity and lifetime totals · T6 — Normalize bounded FACEIT history pages · T7 — Freeze lineups and reconcile channel links · T8 — Persist claims and publish both teams atomically
- **Blocks:** T10 — Integrate statistics with the EBS scheduler
- **Wave:** 4 · Start after the required inputs are verified.
- **Lane:** Own lane.

## Why (user story)

> **As a** Viewer
> **I want** to see the last 30 completed CS2 matches summarized for each player and keep all five names visible if any history is missing
> **So that** I can compare all five players while watching the stream.
>
> — `spec.md §4, US-01, verbatim` · [Full text](../spec.md)

Connect the history port, checkpoint store and aggregators.

## Inlined context

> Authorize reads, resolve the last confirmed snapshot, schedule bounded work and compute summaries.
>
> — `sad.md §5, EBS, abridged` · [Full text](../sad.md)

> Share the existing provider admission limit and cooldown. Give verification priority. Bound every request and claim. Keep provider calls outside database transactions.
>
> — `sad.md §8, Provider budget, verbatim` · [Full text](../sad.md)

> S->>D: Settle the failed work and keep verified fields
>
> — `sad.md §6, US-05, runtime, abridged` · [Full text](../sad.md)

> Reuse SQLite to retain progress and deduplicate work across viewers and restarts. Publish a frozen ten-player snapshot only after all outcomes are final.
>
> — `adr/0003-persist-match-scoped-statistics.md §Decision outcome, 0003, verbatim` · [Full text](../adr/0003-persist-match-scoped-statistics.md)

> Use the verified minimum for complete histories and mark unsupported fields unavailable.
>
> — `adr/0004-require-five-verified-metrics.md §Decision outcome, 0004, verbatim` · [Full text](../adr/0004-require-five-verified-metrics.md)

> Average verified per-match values and report their sample counts.
>
> — `adr/0006-weight-each-match-equally.md §Decision outcome, 0006, verbatim` · [Full text](../adr/0006-weight-each-match-equally.md)

> **Calculation policy.** Wins is the percentage of known outcomes won. Average kills, deaths and assists separately for K/D/A. Average the individual match ratios for K/D and K/R and individual match ADR. Use verified per-match values or compute from kills, deaths, rounds and damage. Exclude undefined ratios with zero denominators. Average available official Rating and Swing values independently. Never infer them from Elo or kills. Keep full precision until presentation. Use the example's decimal comma, integer K/D/A, two decimal places for ratios, Rating and signed Swing, one for ADR and whole percentages for Wins. Use the same Rating rule for each map. Mark empty samples with —.
>
> — `sad.md §8, calculation policy, verbatim` · [Full text](../sad.md)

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

### AC-02 — Historical window invariant

> Given 31 distinct completed CS2 matches, a duplicate record and one ongoing match, the seven recent metrics use only the newest 30 completed matches. The ongoing match and the oldest completed match contribute nothing to those metrics. A duplicated match counts only once. All players share the current match start as the reference time. Reopening the panel, switching teams or a subsequent roster change does not advance the reference time or refresh completed statistics.
>
> — `spec.md §5, AC-02, verbatim` · [Full text](../spec.md)

### AC-06b — Frozen lineup

> Freeze the original ten identities and team order at the first complete gameplay confirmation. Departures, returns and substitutions within that match leave the snapshot unchanged. Prepare history in advance when a candidate roster is known. Reconcile it with the confirmed lineup and match start before publishing. If collection fails permanently for a field, publish — for it alongside verified values.
>
> — `spec.md §5, AC-06b, verbatim` · [Full text](../spec.md)

### AC-07 — Short history

> Given a player with 12 completed matches, the recent summary uses all 12. The recent results show the newest five distinct completed CS2 matches from the same history, or all available results if fewer than five exist. Show these results left to right from oldest to newest. Use W for a win, L for a loss, D for a draw and — for an unknown outcome. Keep unknown outcomes in their original positions. A short history never removes a player from the roster. Use a shorter sample only when the history is confirmed complete. If retrieval stops after 12 of 30 matches, show only independently verified fields and mark unverified aggregates with —.
>
> — `spec.md §5, AC-07, verbatim` · [Full text](../spec.md)

### AC-08 — Missing history error

> When one player has no history or a lookup fails, all five names remain visible. Other players retain their available figures. Keep unavailable fields visible as — and display measured zeros as zero. Missing records never expand the recent summary beyond the latest 30 matches. An unknown map count displays —, while a confirmed absence of matches displays 0. Give every contributing match equal weight. Average per-match K/D, K/R, ADR, K/D/A components, Rating and Swing. Wins is the share of wins among known outcomes. For a verified match window with missing individual values, calculate each aggregate from the matches with the required data and show its contributing match count. If none contribute, show —. For example, 16 matches on Dust II with 14 ratings produce a map count of 16 and an average based on 14 ratings.
>
> — `spec.md §5, AC-08, verbatim` · [Full text](../spec.md)

### AC-11 — Independent map window

> Given 42 completed CS2 matches in the last 30 days and an older match, the map section counts all 42 recent matches on maps in the pool, including the 12 outside the summary. It excludes the older match, CS:GO and ongoing games. If 16 of those matches were on Dust II with a mean Rating of 1,66, the entry reads DUS 16 1,66. A pool map with no games remains visible with 0 and —. The summary still uses only the latest 30 completed CS2 matches.
>
> — `spec.md §5, AC-11, verbatim` · [Full text](../spec.md)

## Checklist

- [ ] Add a failing regression case in `backend/tests/test_stats_worker.py`.
- [ ] Connect the history port, checkpoint store and aggregators. Revalidate candidate records at confirmation and settle unavailable fields without losing verified data. `backend/app/statistics/worker.py`.
- [ ] Run the affected pytest suite and Ruff checks.

## Edge cases

| Case | Behaviour |
|---|---|
| Failed provider step | Use a 60-second lease, a 15-second request timeout and retry delays of 5 and 30 seconds. |

## Definition of Done

- [ ] Worker tests simulate restart, three failed attempts, a longer provider cooldown and successful completion after partial history.
- [ ] Run the affected pytest suite and Ruff checks. Verify the inlined constraints.
