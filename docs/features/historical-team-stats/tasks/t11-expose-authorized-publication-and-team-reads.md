---
id: "T11"
title: "Expose authorized publication and team reads"
layer: "ports"
deps: ["T10"]
blocks: ["T17"]
acs: ["AC-01","AC-03","AC-06","AC-10"]
files_hint: ["backend/app/statistics/routes.py","backend/app/statistics/schemas.py","backend/app/statistics/read.py","backend/app/main.py","backend/tests/test_stats_api.py","backend/app/matches/errors.py"]
owner: "Backend Lead"
estimate: "8h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T11 — Expose authorized publication and team reads

## Place in the sequence

- **Blocked by:** T10 — Integrate statistics with the EBS scheduler
- **Blocks:** T17 — Verify the integrated statistics lifecycle
- **Wave:** 6 · Start after the required inputs are verified.
- **Lane:** Serialize overlapping edits with T10.

## Why (user story)

> **As a** Broadcaster
> **I want** the cards to follow my linked profile's last confirmed match automatically
> **So that** viewers can inspect the confirmed lineup until a new game starts.
>
> — `spec.md §4, US-05, verbatim` · [Full text](../spec.md)

Resolve the authorized link, current publication and frozen membership in one read.

## Inlined context

> Authorize reads, resolve the last confirmed snapshot, schedule bounded work and compute summaries.
>
> — `sad.md §5, EBS, abridged` · [Full text](../sad.md)

> Verify signed Twitch channel and viewer role. Resolve frozen membership and current link server-side in the same read as the statistics. Deny stale or foreign contexts.
>
> — `sad.md §8, Authorization, verbatim` · [Full text](../sad.md)

> S->>D: Read the last confirmed generation for the current link
>
> — `sad.md §6, US-05, runtime, abridged` · [Full text](../sad.md)

> Keep the selected-team read for published snapshots. A separate channel-scoped availability projection exposes preparation and publication without changing the legacy roster response.
>
> — `adr/0002-separate-team-statistics-reads.md §Decision outcome, 0002, verbatim` · [Full text](../adr/0002-separate-team-statistics-reads.md)

> Freeze the first confirmed lineup and keep the last published snapshot through substitution, cancellation and completion. Clear on new confirmation, link or access change. Show match-level loading during preparation.
>
> — `adr/0008-publish-a-frozen-match-snapshot.md §Decision outcome, 0008, verbatim` · [Full text](../adr/0008-publish-a-frozen-match-snapshot.md)

> Show only public player data for the authorized channel's last confirmed snapshot under its current link. Verify zero cross-channel disclosures during channel switches, expired access and delayed responses. Keep private account data and credentials outside the viewer surface.
>
> — `spec.md §6.1, privacy, verbatim` · [Full text](../spec.md)

If a slice conflicts with the implementation, consult its linked source before proceeding.

## Data delta

Read the existing statistics tables.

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

- `GET /api/v1/channels/{channel_id}/historical-team-stats` with signed Twitch Bearer JWT. 200 absent, loading or published. Loading and published include link_token, faceit_match_id and generation. Published adds two ordered teams with team_position and team_name.
— `contracts/openapi.yaml §paths, getChannelStatsPublication, abridged` · [Full text](../contracts/openapi.yaml)

- `GET /api/v1/channels/{channel_id}/historical-team-stats/teams/{team_position}` with signed Twitch Bearer JWT. Send link_token, faceit_match_id and generation as required query parameters. 200 echoes context, team_position, gameplay_started_at, linked_faceit_player_id or null and five ordered players with faceit_player_id, nickname, avatar_url, country, elo, skill_level, recent, lifetime, metrics and maps.
— `contracts/openapi.yaml §paths, getChannelTeamStats, abridged` · [Full text](../contracts/openapi.yaml)

Use Cache-Control no-store and the top-level code and message envelope. Handle 401 matches.invalid_token with WWW-Authenticate, 403 matches.access_denied, 429 matches.roster_rate_limited with Retry-After, 500 matches.storage_read_failed and 503 matches.authorization_unavailable.
— `contracts/openapi.yaml §components.responses, viewer reads, abridged` · [Full text](../contracts/openapi.yaml)

## Acceptance criteria

### AC-01 — Desktop team comparison

> Given a confirmed five-player team and complete history, when a viewer hovers over its team icon, the panel shows all five cards in roster order. Each card shows the avatar, country flag, nickname, Elo, skill level, linked-player indicator where applicable, five recent results, a map breakdown and a separate statistics strip. The Last 30 days section lists the full FACEIT CS2 matchmaking pool fixed at match start, using a common window from exactly 30 days before the current match start through that start, including both boundaries. Each entry shows its short name, the number of completed matches on that map and their average FACEIT Rating, for example DUS 16 1,66. A map with no matches shows 0 and —. The strip labels the Last 30 matches and displays Wins, Rating, Swing, K/D/A, K/D, K/R and ADR in that order. The combined account-wide CS2 and CS:GO match count appears beside the strip as Matches. If the CS:GO count cannot be verified, show the verified lifetime CS2 count as Matches (CS2). If neither the combined count nor the CS2 count is verified, show —. All values are visible without hovering over individual players. Both teams become selectable together only after all ten cards have reached a final outcome. Until then show a match-level loading status without team cards.
>
> — `spec.md §5, AC-01, verbatim` · [Full text](../spec.md)

### AC-03 — Linked player

> When the selected team includes the linked player, only that card carries the linked-player highlight. A matching nickname alone does not qualify a player for this highlight.
>
> — `spec.md §5, AC-03, verbatim` · [Full text](../spec.md)

### AC-06 — Match changes

> After a confirmed match ends or is cancelled, all authorized viewers, including new arrivals, can still open either team from the last published snapshot. A room announcement alone does not replace it. When FACEIT confirms a new ongoing match with a complete roster, close the old panel, clear the selection and discard late data. Show loading until both new teams are ready, then offer both for a fresh selection. A link change clears the previous profile immediately.
>
> — `spec.md §5, AC-06, verbatim` · [Full text](../spec.md)

### AC-10 — Viewer authorization

> A viewer can inspect the current team's statistics only within the authorized channel. Selecting a team cannot change the broadcaster's linked profile or the shared match. On access expiry or channel change, immediately close the panel, clear its selection and discard late results from the previous access context.
>
> — `spec.md §5, AC-10, verbatim` · [Full text](../spec.md)

## Checklist

- [ ] Add a failing regression case in `backend/tests/test_stats_api.py`.
- [ ] Resolve the authorized link, current publication and frozen membership in one read. Implement both GET routes and closed schemas with top-level errors. Register them with the EBS. Enforce the read policies approved in T1 and keep the existing roster error envelope intact. `backend/app/statistics/routes.py`, `backend/app/statistics/schemas.py`, `backend/app/statistics/read.py`, `backend/app/main.py`, `backend/app/matches/errors.py`.
- [ ] Run the affected pytest suite and Ruff checks.

## Edge cases

| Case | Behaviour |
|---|---|
| Stale or malformed selection | Reject stale selections with 403 before returning data. A malformed selection must not leak a framework 422 body. |

## Definition of Done

- [ ] API tests cover absent, loading, published, selected-team order, linked identity, all five error statuses and unchanged legacy roster responses.
- [ ] Run the affected pytest suite and Ruff checks. Verify the inlined constraints.
