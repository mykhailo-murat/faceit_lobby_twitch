"""Store temporary demo sessions independently of real matches."""

import sqlalchemy as sa
from alembic import op

revision = "0013"
down_revision = "0012"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "channel_demos",
        sa.Column("twitch_channel_id", sa.Text(), primary_key=True),
        sa.Column("token", sa.Text(), nullable=False),
        sa.Column("expires_at_ms", sa.Integer(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("channel_demos")
