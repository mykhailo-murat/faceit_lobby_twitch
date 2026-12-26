# Data model audit — historical-team-stats

2026-12-26 · S / quick · Checks passed.

## Staged migrations

- `docs/features/historical-team-stats/migrations/01_create_match_stats_snapshots.up.sql` and `docs/features/historical-team-stats/migrations/01_create_match_stats_snapshots.down.sql`
- `docs/features/historical-team-stats/migrations/02_create_match_stats_players.up.sql` and `docs/features/historical-team-stats/migrations/02_create_match_stats_players.down.sql`
- `docs/features/historical-team-stats/migrations/03_create_channel_stats_publications.up.sql` and `docs/features/historical-team-stats/migrations/03_create_channel_stats_publications.down.sql`

The files are staged in the feature directory. During implement, promote the pairs in order to Alembic under `backend/migrations/versions/`. The current head is 0009. Check the next revision number at promotion time. The expected value is 0010. Execute one SQL statement at a time. Rollback drops the tables and their statistics.

## Checks

- Names, natural keys, TEXT, INTEGER, explicit nullability and indexes follow the existing schema. Three new tables require no changes to existing columns. Keys or indexes cover every FK. Each CREATE has a corresponding DROP.
- On a temporary SQLite database at Alembic revision 0009, the upgrade ran twice and the downgrade ran twice in reverse order. The foreign_key_check found no violations. The original schema was restored exactly. A minimal schema also verified linked inserts and the query plans for due work and roster reads.
- Mermaid cardinalities and attributes passed structural checks. mmdc was unavailable.
- Checked `backend/app/channels/models.py` and `backend/app/matches/models.py`. ChannelLink.twitch_channel_id and faceit_player_id, Match.faceit_match_id and MatchRosterPlayer.faceit_player_id map to TEXT. Match.gameplay_started_at maps to nullable INTEGER. Positions and nickname come from MatchRosterPlayer. Only candidates may have NULL positions. MatchTeam.team_name is stored by position in JSON. The snapshot preserves the first confirmation independently of later Match updates.
- The existing models and schema agree. ORM mappings for the three new tables belong to implement. Update the publication pointer in the channel link transaction. No schema corrections or open questions remain.

## Next

`/sdd:api historical-team-stats` for the separate team statistics read.
