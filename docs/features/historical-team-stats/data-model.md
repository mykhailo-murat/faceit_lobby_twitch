---
status: Draft
owner: "Backend Lead"
reviewers: []
updated_at: "2026-12-26"
feature_size: "S"
---

# Data model — historical-team-stats

## ER diagram

```mermaid
erDiagram
    matches ||--o| match_stats_snapshots : "has"
    match_stats_snapshots ||--o{ match_stats_players : "contains"
    match_stats_players ||--o{ channel_stats_publications : "determines access"
    channel_links ||--o| channel_stats_publications : "points to"
    matches {
        TEXT faceit_match_id PK
    }
    channel_links {
        TEXT twitch_channel_id PK
        TEXT faceit_player_id
    }
    match_stats_snapshots {
        TEXT faceit_match_id PK FK
        INTEGER generation
        INTEGER gameplay_started_at
        TEXT map_pool_version
        TEXT map_pool
        TEXT team_names
        INTEGER published_at_ms
    }
    match_stats_players {
        TEXT faceit_match_id PK FK
        TEXT faceit_player_id PK
        INTEGER team_position
        INTEGER player_position
        TEXT nickname
        TEXT avatar_url
        TEXT country
        INTEGER elo
        INTEGER skill_level
        TEXT work_state
        INTEGER attempt_count
        INTEGER next_due_at_ms
        TEXT claim_token
        INTEGER claim_until_ms
        TEXT progress
        TEXT outcome
    }
    channel_stats_publications {
        TEXT twitch_channel_id PK FK
        TEXT faceit_player_id FK
        TEXT link_token FK
        TEXT faceit_match_id FK
    }
```

## Entities

The EBS stores one aggregate per match in SQLite. Times with the `_ms` suffix use UTC milliseconds since the Unix epoch. Application code validates JSON stored as TEXT. Enable `foreign_keys` to enforce references.

### `match_stats_snapshots`

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `faceit_match_id` | TEXT | NOT NULL PRIMARY KEY | Match key |
| `generation` | INTEGER | NOT NULL | Preparation generation. Increments when the candidate lineup changes and on confirmation. |
| `gameplay_started_at` | INTEGER | NULL | First confirmed start in Unix seconds. NULL for a candidate. |
| `map_pool_version` | TEXT | NULL | Pool version at match start |
| `map_pool` | TEXT | NULL | Ordered JSON with stable map IDs and short names |
| `team_names` | TEXT | NULL | JSON with two team names in position order. Unknown names are allowed. |
| `published_at_ms` | INTEGER | NULL | Joint publication time. NULL until complete. |

`FOREIGN KEY (faceit_match_id) REFERENCES matches (faceit_match_id)`

### `match_stats_players`

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `faceit_match_id` | TEXT | NOT NULL | Match |
| `faceit_player_id` | TEXT | NOT NULL | Player identity |
| `team_position` | INTEGER | NULL | Team in the confirmed lineup |
| `player_position` | INTEGER | NULL | Position within the team |
| `nickname` | TEXT | NOT NULL | Nickname at lineup freeze |
| `avatar_url` | TEXT | NULL | Public avatar |
| `country` | TEXT | NULL | Country code |
| `elo` | INTEGER | NULL | Verified Elo |
| `skill_level` | INTEGER | NULL | FACEIT skill level |
| `work_state` | TEXT | NOT NULL | pending, claimed, done or dead_letter |
| `attempt_count` | INTEGER | NOT NULL | Attempts for the current step |
| `next_due_at_ms` | INTEGER | NULL | Next due time |
| `claim_token` | TEXT | NULL | Unique claim token |
| `claim_until_ms` | INTEGER | NULL | Lease expiry |
| `progress` | TEXT | NULL | JSON checkpoint |
| `outcome` | TEXT | NULL | Final card as JSON |

`PRIMARY KEY (faceit_match_id, faceit_player_id)` · `UNIQUE (faceit_match_id, team_position, player_position)` · `FOREIGN KEY (faceit_match_id) REFERENCES match_stats_snapshots (faceit_match_id)`

### `channel_stats_publications`

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `twitch_channel_id` | TEXT | NOT NULL PRIMARY KEY | Channel |
| `faceit_player_id` | TEXT | NOT NULL | Linked player in the lineup |
| `link_token` | TEXT | NOT NULL | New opaque token when the link or match changes |
| `faceit_match_id` | TEXT | NOT NULL | Last confirmed match |

`FOREIGN KEY (twitch_channel_id) REFERENCES channel_links (twitch_channel_id)` · `FOREIGN KEY (faceit_match_id, faceit_player_id) REFERENCES match_stats_players (faceit_match_id, faceit_player_id)`

### Lifecycle

- A candidate has no positions or start time. The first complete confirmation freezes the start, map pool and two teams of five distinct players in one transaction. The EBS increments the generation, removes extra candidates, resets claims and checks collected data against player IDs and both windows. Repeated events reuse the frozen lineup. Set both positions together.
- In the same transaction, the EBS switches affected channels to the new match. Until the publication time is set, the response contains only the loading state. Once all ten outcomes are final, the EBS verifies both teams and records the publication time once. Substitutions, completion and cancellation preserve the snapshot.
- After authorization, the EBS checks the channel and player against the current link and verifies the token, match, generation and publication in one read. It returns the selected team and highlights the linked player by ID. Changing the link deletes the pointer in the same transaction. A new link receives a fresh token even when the channel returns to the same player. Team selection stays local to the viewer.
- Retain the snapshot while at least one current channel references it. When the last reference disappears or a candidate is rejected, stop work and delete child rows before the root in one transaction. Check current links and active candidates before cleanup. Each claim receives a unique token.

### Work and recovery

The work key comprises the match, frozen start and player. Before confirmation, use the candidate generation. The scheduler prioritizes match verification. Claiming due work atomically sets the row to `claimed`, increments the attempt counter and starts a 60-second lease. The FACEIT request runs outside the transaction with a timeout of up to 15 seconds. Writing the result requires a valid lease and matching token, generation, start and state. After restart, an expired lease counts as a failed attempt.

Allow three attempts per step with delays of 5 and 30 seconds. Honor any longer shared provider cooldown. After a successful step, save the checkpoint and reset the counter for the next step. A permanent failure or exhausted budget sets the row to `dead_letter` and preserves verified fields. Both terminal states require an outcome. Clear the lease, due time and intermediate data.

### Payloads

- `progress` contains the step, cursor, completeness flags for both windows and verified records keyed by match ID with completion time, game, map, result and available numeric fields. Keep only necessary public data. Replaying a page updates records by ID.
- `outcome` contains `recent` (up to five results, oldest first, W/L/D/null), `metrics` (wins, rating, swing, kills, deaths, assists, kd, kr, adr), `maps` keyed by map ID and `lifetime` with separate cs2 and csgo counts. Store `value` and `count` per metric. For each map store `matches`, `rating.value` and `rating.count`. Use null for unknown values and 0 for measured zeros.
- Weight verified values equally across the latest 30 distinct CS2 matches completed by the start time, inclusive. Wins is the share of wins among known outcomes. Missing values never extend the sample. A confirmed short history supports aggregation. If pagination stops early, retain only independently verified fields.
- For each map in the pool, count all completed CS2 matches from 2,592,000 seconds before the start through the start, inclusive. Reporting zero matches requires verified coverage. Average only available Rating values. The combined count requires both games. Show Matches (CS2) when only CS2 is verified.

## Indexes

| Index | Columns | Query it serves |
|---|---|---|
| match_stats_snapshots PK | faceit_match_id | Find the generation and start time to verify a claim or publication |
| match_stats_players PK | faceit_match_id, faceit_player_id | Deduplicate players, reconcile the lineup, count final cards and support the snapshot FK |
| match_stats_players UNIQUE | faceit_match_id, team_position, player_position | Read five cards in roster order |
| ix_match_stats_players_due | work_state, next_due_at_ms, faceit_match_id, faceit_player_id | Select due pending work in time and key order |
| ix_match_stats_players_lease | claim_until_ms | Find expired claims after shutdown |
| channel_stats_publications PK | twitch_channel_id | Read the current snapshot by authorized channel and support the link FK |
| ix_channel_stats_publications_player | faceit_match_id, faceit_player_id | Check player references and remaining channels before cleanup |

## Test fixtures

Use a temporary SQLite database with the current revisions for pytest. Fixtures cover two teams of five, two channels sharing one match, 42 matches in 30 days, 16 games on one map with 14 ratings, interrupted history after 12 records and an expired claim. The migrations require no seed data.
