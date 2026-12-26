"""Promote create match stats snapshots."""

from alembic import op

revision = "0010"
down_revision = "0009"
branch_labels = None
depends_on = None


def upgrade() -> None:
    for statement in """CREATE TABLE IF NOT EXISTS match_stats_snapshots (
    faceit_match_id TEXT NOT NULL PRIMARY KEY,
    generation INTEGER NOT NULL,
    gameplay_started_at INTEGER,
    map_pool_version TEXT,
    map_pool TEXT,
    team_names TEXT,
    published_at_ms INTEGER,
    FOREIGN KEY (faceit_match_id) REFERENCES matches (faceit_match_id)
);""".split(";"):
        if statement.strip():
            op.execute(statement)


def downgrade() -> None:
    for statement in """DROP TABLE IF EXISTS match_stats_snapshots;""".split(";"):
        if statement.strip():
            op.execute(statement)
