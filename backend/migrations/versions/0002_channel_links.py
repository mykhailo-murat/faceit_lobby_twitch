"""Create the persistent channel link table."""

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
CREATE TABLE IF NOT EXISTS channel_links (
    twitch_channel_id TEXT NOT NULL PRIMARY KEY,
    faceit_player_id TEXT NOT NULL,
    faceit_nickname TEXT NOT NULL,
    faceit_profile_url TEXT NOT NULL
);
""")


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS channel_links;")
