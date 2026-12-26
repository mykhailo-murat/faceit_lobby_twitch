"""Promote create channel stats publications."""

from alembic import op

revision = "0012"
down_revision = "0011"
branch_labels = None
depends_on = None


def upgrade() -> None:
    for statement in """CREATE TABLE IF NOT EXISTS channel_stats_publications (
    twitch_channel_id TEXT NOT NULL PRIMARY KEY,
    faceit_player_id TEXT NOT NULL,
    link_token TEXT NOT NULL,
    faceit_match_id TEXT NOT NULL,
    FOREIGN KEY (twitch_channel_id) REFERENCES channel_links (twitch_channel_id),
    FOREIGN KEY (faceit_match_id, faceit_player_id) REFERENCES match_stats_players (faceit_match_id, faceit_player_id)
);

CREATE INDEX IF NOT EXISTS ix_channel_stats_publications_player
    ON channel_stats_publications (faceit_match_id, faceit_player_id);""".split(";"):
        if statement.strip():
            op.execute(statement)


def downgrade() -> None:
    for statement in """DROP INDEX IF EXISTS ix_channel_stats_publications_player;
DROP TABLE IF EXISTS channel_stats_publications;""".split(";"):
        if statement.strip():
            op.execute(statement)
