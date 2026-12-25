# API sync report — historical-team-stats

2026-12-26 · S / quick · OpenAPI 3.1.0 · 0.1.0

[Contract](openapi.yaml) · [Events](events.md) · [Data model](../data-model.md) · [SAD](../sad.md) · [Specification](../spec.md)

## Field origins

Column sources refer to the data model. `high` identifies a direct field or JSON path. `medium` identifies a computed projection or transport rule. The token, match and generation appear only in loading and published. Teams appear only in published.

| Path | Origin | Confidence |
|---|---|---|
| `getChannelStatsPublication.path.channel_id` | channel_stats_publications.twitch_channel_id · AC-10 | high |
| `getChannelStatsPublication.200.link_token` | channel_stats_publications.link_token | high |
| `getChannelStatsPublication.200.faceit_match_id` | channel_stats_publications.faceit_match_id | high |
| `getChannelStatsPublication.200.generation` | match_stats_snapshots.generation | high |
| `getChannelStatsPublication.error.code` | backend/app/matches/errors.py · ERRORS, projection of code | medium |
| `getChannelStatsPublication.error.message` | backend/app/matches/errors.py · ERRORS, projection of message | medium |
| `getChannelStatsPublication.headers.Cache-Control` | Private response protection under spec §6.1 and routes.py | medium |
| `getChannelStatsPublication.headers.WWW-Authenticate` | 401 · match_error | medium |
| `getChannelStatsPublication.headers.Retry-After` | 429 · match_error | medium |
| `getChannelStatsPublication.security.BearerAuth` | SAD §8 · signed channel and role | medium |
| `getChannelTeamStats.path.channel_id` | channel_stats_publications.twitch_channel_id · AC-10 | high |
| `getChannelTeamStats.query.link_token` | channel_stats_publications.link_token | high |
| `getChannelTeamStats.200.link_token` | channel_stats_publications.link_token | high |
| `getChannelTeamStats.query.faceit_match_id` | channel_stats_publications.faceit_match_id | high |
| `getChannelTeamStats.200.faceit_match_id` | channel_stats_publications.faceit_match_id | high |
| `getChannelTeamStats.query.generation` | match_stats_snapshots.generation | high |
| `getChannelTeamStats.200.generation` | match_stats_snapshots.generation | high |
| `getChannelTeamStats.error.code` | backend/app/matches/errors.py · ERRORS, projection of code | medium |
| `getChannelTeamStats.error.message` | backend/app/matches/errors.py · ERRORS, projection of message | medium |
| `getChannelTeamStats.headers.Cache-Control` | Private response protection under spec §6.1 and routes.py | medium |
| `getChannelTeamStats.headers.WWW-Authenticate` | 401 · match_error | medium |
| `getChannelTeamStats.headers.Retry-After` | 429 · match_error | medium |
| `getChannelTeamStats.security.BearerAuth` | SAD §8 · signed channel and role | medium |
| `getChannelStatsPublication.200.state` | channel_stats_publications + match_stats_snapshots.published_at_ms · missing pointer, NULL or publication time | medium |
| `getChannelStatsPublication.200.teams` | match_stats_snapshots.team_names · two positions | high |
| `getChannelStatsPublication.200.teams[].team_position` | match_stats_players.team_position | high |
| `getChannelStatsPublication.200.teams[].team_name` | match_stats_snapshots.team_names by position | high |
| `getChannelTeamStats.path.team_position` | match_stats_players.team_position | high |
| `getChannelTeamStats.200.team_position` | match_stats_players.team_position | high |
| `getChannelTeamStats.200.gameplay_started_at` | match_stats_snapshots.gameplay_started_at | high |
| `getChannelTeamStats.200.linked_faceit_player_id` | channel_stats_publications.faceit_player_id · NULL for the other team | medium |
| `getChannelTeamStats.200.players` | match_stats_players.player_position · AC-01 | high |
| `getChannelTeamStats.200.players[].faceit_player_id` | match_stats_players.faceit_player_id | high |
| `getChannelTeamStats.200.players[].nickname` | match_stats_players.nickname | high |
| `getChannelTeamStats.200.players[].avatar_url` | match_stats_players.avatar_url | high |
| `getChannelTeamStats.200.players[].country` | match_stats_players.country | high |
| `getChannelTeamStats.200.players[].elo` | match_stats_players.elo | high |
| `getChannelTeamStats.200.players[].skill_level` | match_stats_players.skill_level | high |
| `getChannelTeamStats.200.players[].recent` | match_stats_players.outcome.recent | high |
| `getChannelTeamStats.200.players[].lifetime` | match_stats_players.outcome.lifetime | high |
| `getChannelTeamStats.200.players[].lifetime.cs2` | match_stats_players.outcome.lifetime.cs2 | high |
| `getChannelTeamStats.200.players[].lifetime.csgo` | match_stats_players.outcome.lifetime.csgo | high |
| `getChannelTeamStats.200.players[].metrics` | match_stats_players.outcome.metrics | high |
| `getChannelTeamStats.200.players[].maps` | match_stats_players.outcome.maps | high |
| `getChannelTeamStats.200.players[].metrics.wins.value` | match_stats_players.outcome.metrics.wins.value | high |
| `getChannelTeamStats.200.players[].metrics.wins.count` | match_stats_players.outcome.metrics.wins.count | high |
| `getChannelTeamStats.200.players[].metrics.rating.value` | match_stats_players.outcome.metrics.rating.value | high |
| `getChannelTeamStats.200.players[].metrics.rating.count` | match_stats_players.outcome.metrics.rating.count | high |
| `getChannelTeamStats.200.players[].metrics.swing.value` | match_stats_players.outcome.metrics.swing.value | high |
| `getChannelTeamStats.200.players[].metrics.swing.count` | match_stats_players.outcome.metrics.swing.count | high |
| `getChannelTeamStats.200.players[].metrics.kills.value` | match_stats_players.outcome.metrics.kills.value | high |
| `getChannelTeamStats.200.players[].metrics.kills.count` | match_stats_players.outcome.metrics.kills.count | high |
| `getChannelTeamStats.200.players[].metrics.deaths.value` | match_stats_players.outcome.metrics.deaths.value | high |
| `getChannelTeamStats.200.players[].metrics.deaths.count` | match_stats_players.outcome.metrics.deaths.count | high |
| `getChannelTeamStats.200.players[].metrics.assists.value` | match_stats_players.outcome.metrics.assists.value | high |
| `getChannelTeamStats.200.players[].metrics.assists.count` | match_stats_players.outcome.metrics.assists.count | high |
| `getChannelTeamStats.200.players[].metrics.kd.value` | match_stats_players.outcome.metrics.kd.value | high |
| `getChannelTeamStats.200.players[].metrics.kd.count` | match_stats_players.outcome.metrics.kd.count | high |
| `getChannelTeamStats.200.players[].metrics.kr.value` | match_stats_players.outcome.metrics.kr.value | high |
| `getChannelTeamStats.200.players[].metrics.kr.count` | match_stats_players.outcome.metrics.kr.count | high |
| `getChannelTeamStats.200.players[].metrics.adr.value` | match_stats_players.outcome.metrics.adr.value | high |
| `getChannelTeamStats.200.players[].metrics.adr.count` | match_stats_players.outcome.metrics.adr.count | high |
| `getChannelTeamStats.200.players[].maps[].map_id` | match_stats_snapshots.map_pool · map_id | high |
| `getChannelTeamStats.200.players[].maps[].short_name` | match_stats_snapshots.map_pool · short_name | high |
| `getChannelTeamStats.200.players[].maps[].matches` | match_stats_players.outcome.maps[map_id].matches | high |
| `getChannelTeamStats.200.players[].maps[].rating` | match_stats_players.outcome.maps[map_id].rating | high |
| `getChannelTeamStats.200.players[].maps[].rating.value` | match_stats_players.outcome.maps[map_id].rating.value | high |
| `getChannelTeamStats.200.players[].maps[].rating.count` | match_stats_players.outcome.maps[map_id].rating.count | high |

## Drift findings

1. ✓ **Endpoint ↔ data model.** Both GET operations read the current pointer and snapshot. The team read adds five player rows. Internal work, drafts and claim tokens stay in the EBS. ADR 0002 preserves the separate roster contract.
2. ✓ **Error codes ↔ registry.** Checked every status and code pair in [ERRORS](../../../../backend/app/matches/errors.py). 401 `matches.invalid_token`, 403 `matches.access_denied`, 429 `matches.roster_rate_limited`, 500 `matches.storage_read_failed`, 503 `matches.authorization_unavailable`. The new routes project `detail.code` and `detail.message` to the top level. The existing `match_error` returns a nested object. Preserve headers and the separate roster format during implementation.
3. ✓ **Validation ↔ constraints.** IDs are nonempty strings. The match ID limit of 256 comes from the [existing schema](../../../../backend/app/matches/schemas.py). Positions 1 and 2, five cards, up to five results and 30 contributions follow the roster and acceptance criteria. Map counts may exceed 30. The service checks unique IDs, ordering, pool coverage, membership and rating counts against match counts.
4. ✓ **OpenAPI ↔ sequences.** Each US-01–US-05 scenario maps to a response or local action. Additional transport branches appear below. Events.md maps preparation and publication to SQLite transitions.

## Coverage

| Story | Criteria | Operation and outcome |
|---|---|---|
| US-01 | AC-01, AC-02, AC-07, AC-08, AC-11 | getChannelStatsPublication 200 loading or published. getChannelTeamStats 200 for complete, short and interrupted histories. Separate game totals and contribution counts. Map counts can be zero, unknown or verified. |
| US-02 | AC-03 | getChannelTeamStats 200 with an ID or null. Matching nicknames do not affect highlighting. |
| US-03 | AC-04, AC-09 | Both GET operations return 200. Switching teams triggers a new read. Dismissal, scrolling and discarding late responses are local. |
| US-04 | AC-05, AC-09, AC-10 | getChannelTeamStats 200 for an authorized team, 500 for a temporary failure and 401 or 403 for denied access. Each viewer controls their own panel. |
| US-05 | AC-06, AC-06b, AC-10 | getChannelStatsPublication 200 absent, loading or published. getChannelTeamStats 403 for stale context. Events.md covers duplicates, candidates, roster changes, completion, retries, expired claims and terminal failures. |

## Open questions

| ID | Owner | Due | Question |
|---|---|---|---|
| OQ-01 | sequences | Before contract finalization | Add the 429 branch for both reads. Confirm how the current channel quota is shared between roster and statistics and how the client handles Retry-After. |
| OQ-02 | sequences | Before contract finalization | Add a 503 branch for unavailable authorization checks. Clarify panel clearing and recovery after successful revalidation. |
| OQ-03 | sequences | Before contract finalization | Clarify invalid selections and stale tokens. The contract uses 403 without cards. During implementation, check that automatic FastAPI validation does not return its own 422. |

## Verification

OpenAPI Spec Validator 0.9.0 accepted the document. JSON Schema Draft 2020-12 validated 14 response examples and the parameter examples. Checks covered five stories, 12 criteria, five error codes, five distinct player IDs, linked-player membership and map rating counts. Verification covers the contract. The new routes belong to the implementation stage.

For additional linting, run `spectral lint docs/features/historical-team-stats/contracts/openapi.yaml` with the OpenAPI ruleset. Spectral was unavailable locally.

## Next

`/sdd:screens historical-team-stats` for web-frontend.
