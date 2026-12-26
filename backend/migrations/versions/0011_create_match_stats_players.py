"""Promote create match stats players."""

from alembic import op

revision = "0011"
down_revision = "0010"
branch_labels = None
depends_on = None


def upgrade() -> None:
    for statement in """CREATE TABLE IF NOT EXISTS match_stats_players (
    faceit_match_id TEXT NOT NULL,
    faceit_player_id TEXT NOT NULL,
    team_position INTEGER,
    player_position INTEGER,
    nickname TEXT NOT NULL,
    avatar_url TEXT,
    country TEXT,
    elo INTEGER,
    skill_level INTEGER,
    work_state TEXT NOT NULL,
    attempt_count INTEGER NOT NULL,
    next_due_at_ms INTEGER,
    claim_token TEXT,
    claim_until_ms INTEGER,
    progress TEXT,
    outcome TEXT,
    PRIMARY KEY (faceit_match_id, faceit_player_id),
    UNIQUE (faceit_match_id, team_position, player_position),
    FOREIGN KEY (faceit_match_id) REFERENCES match_stats_snapshots (faceit_match_id)
);

CREATE INDEX IF NOT EXISTS ix_match_stats_players_due
    ON match_stats_players (work_state, next_due_at_ms, faceit_match_id, faceit_player_id);

CREATE INDEX IF NOT EXISTS ix_match_stats_players_lease
    ON match_stats_players (claim_until_ms);""".split(";"):
        if statement.strip():
            op.execute(statement)


def downgrade() -> None:
    for statement in """DROP INDEX IF EXISTS ix_match_stats_players_lease;
DROP INDEX IF EXISTS ix_match_stats_players_due;
DROP TABLE IF EXISTS match_stats_players;""".split(";"):
        if statement.strip():
            op.execute(statement)
