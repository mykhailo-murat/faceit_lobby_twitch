"""Promoted migration: create player match selections."""

from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    for statement in """CREATE TABLE IF NOT EXISTS player_match_selections (
    faceit_player_id TEXT NOT NULL PRIMARY KEY,
    latest_faceit_match_id TEXT NOT NULL,
    latest_started_at INTEGER NOT NULL,
    FOREIGN KEY (latest_faceit_match_id) REFERENCES matches (faceit_match_id)
);

CREATE INDEX IF NOT EXISTS ix_player_match_selections_latest_match
    ON player_match_selections (latest_faceit_match_id);
""".split(";"):
        if statement.strip():
            op.execute(statement + ";")


def downgrade() -> None:
    for statement in """DROP INDEX IF EXISTS ix_player_match_selections_latest_match;
DROP TABLE IF EXISTS player_match_selections;
""".split(";"):
        if statement.strip():
            op.execute(statement + ";")
