"""Promoted migration: create canonical matches."""

from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    for statement in """CREATE TABLE IF NOT EXISTS matches (
    faceit_match_id TEXT NOT NULL PRIMARY KEY,
    lifecycle_state TEXT NOT NULL,
    gameplay_started_at INTEGER,
    roster_valid INTEGER NOT NULL,
    last_eligible_verified_at_ms INTEGER,
    first_failure_at_ms INTEGER,
    terminal_observed_at_ms INTEGER,
    requires_recheck INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS match_teams (
    faceit_match_id TEXT NOT NULL,
    team_position INTEGER NOT NULL,
    team_name TEXT,
    PRIMARY KEY (faceit_match_id, team_position),
    FOREIGN KEY (faceit_match_id) REFERENCES matches (faceit_match_id)
);

CREATE TABLE IF NOT EXISTS match_roster_players (
    faceit_match_id TEXT NOT NULL,
    faceit_player_id TEXT NOT NULL,
    team_position INTEGER NOT NULL,
    player_position INTEGER NOT NULL,
    nickname TEXT NOT NULL,
    PRIMARY KEY (faceit_match_id, faceit_player_id),
    UNIQUE (faceit_match_id, team_position, player_position),
    FOREIGN KEY (faceit_match_id, team_position)
        REFERENCES match_teams (faceit_match_id, team_position)
);
""".split(";"):
        if statement.strip():
            op.execute(statement + ";")


def downgrade() -> None:
    for statement in """DROP TABLE IF EXISTS match_roster_players;
DROP TABLE IF EXISTS match_teams;
DROP TABLE IF EXISTS matches;
""".split(";"):
        if statement.strip():
            op.execute(statement + ";")
