"""Promoted migration: create match intake work."""

from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    for statement in """CREATE TABLE IF NOT EXISTS match_event_receipts (
    event_key TEXT NOT NULL PRIMARY KEY,
    faceit_match_id TEXT NOT NULL,
    event_type TEXT NOT NULL,
    source_event_id TEXT,
    source_timestamp_ms INTEGER,
    received_at_ms INTEGER NOT NULL,
    FOREIGN KEY (faceit_match_id) REFERENCES matches (faceit_match_id)
);

CREATE INDEX IF NOT EXISTS ix_match_event_receipts_match_source_time
    ON match_event_receipts (faceit_match_id, source_timestamp_ms);

CREATE TABLE IF NOT EXISTS match_verification_work (
    faceit_match_id TEXT NOT NULL PRIMARY KEY,
    work_state TEXT NOT NULL,
    generation INTEGER NOT NULL,
    claimed_generation INTEGER,
    observation_started_at_ms INTEGER,
    next_due_at_ms INTEGER,
    consecutive_failures INTEGER NOT NULL,
    last_outcome TEXT NOT NULL,
    FOREIGN KEY (faceit_match_id) REFERENCES matches (faceit_match_id)
);

CREATE INDEX IF NOT EXISTS ix_match_verification_work_due
    ON match_verification_work (
        work_state, claimed_generation, next_due_at_ms, faceit_match_id
    );

CREATE TABLE IF NOT EXISTS match_candidate_players (
    faceit_match_id TEXT NOT NULL,
    faceit_player_id TEXT NOT NULL,
    PRIMARY KEY (faceit_match_id, faceit_player_id),
    FOREIGN KEY (faceit_match_id) REFERENCES matches (faceit_match_id)
);

CREATE INDEX IF NOT EXISTS ix_match_candidate_players_player
    ON match_candidate_players (faceit_player_id, faceit_match_id);
""".split(";"):
        if statement.strip():
            op.execute(statement + ";")


def downgrade() -> None:
    for statement in """DROP INDEX IF EXISTS ix_match_candidate_players_player;
DROP TABLE IF EXISTS match_candidate_players;

DROP INDEX IF EXISTS ix_match_verification_work_due;
DROP TABLE IF EXISTS match_verification_work;

DROP INDEX IF EXISTS ix_match_event_receipts_match_source_time;
DROP TABLE IF EXISTS match_event_receipts;
""".split(";"):
        if statement.strip():
            op.execute(statement + ";")
