"""Backfill reliably older canonical memberships confirmed after migration 0007."""

from alembic import op

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        INSERT OR IGNORE INTO superseded_player_matches (faceit_match_id, faceit_player_id)
        SELECT r.faceit_match_id, r.faceit_player_id
        FROM match_roster_players AS r
        JOIN matches AS m ON m.faceit_match_id = r.faceit_match_id
        JOIN player_match_selections AS s ON s.faceit_player_id = r.faceit_player_id
        WHERE r.faceit_match_id <> s.latest_faceit_match_id
          AND m.gameplay_started_at < s.latest_started_at;
    """)


def downgrade() -> None:
    # Retain valid identity fences: a backfilled row is indistinguishable from a runtime fence.
    pass
