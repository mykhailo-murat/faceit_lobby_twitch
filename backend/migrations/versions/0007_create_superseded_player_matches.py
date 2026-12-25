"""Persist per-player superseded match identity fences."""

from alembic import op

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE superseded_player_matches (
            faceit_match_id TEXT NOT NULL REFERENCES matches(faceit_match_id),
            faceit_player_id TEXT NOT NULL,
            PRIMARY KEY (faceit_match_id, faceit_player_id)
        )
    """)
    # Only a strictly older start establishes precedence from a legacy roster.
    op.execute("""
        INSERT INTO superseded_player_matches (faceit_match_id, faceit_player_id)
        SELECT r.faceit_match_id, r.faceit_player_id
        FROM match_roster_players AS r
        JOIN matches AS m ON m.faceit_match_id = r.faceit_match_id
        JOIN player_match_selections AS s ON s.faceit_player_id = r.faceit_player_id
        WHERE r.faceit_match_id <> s.latest_faceit_match_id
          AND m.gameplay_started_at < s.latest_started_at
    """)


def downgrade() -> None:
    op.execute("DROP TABLE superseded_player_matches")
