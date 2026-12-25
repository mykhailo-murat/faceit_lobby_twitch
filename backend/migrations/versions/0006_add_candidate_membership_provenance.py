"""Persist authoritative candidate membership provenance."""

from alembic import op

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE match_verification_work ADD COLUMN candidate_membership_verified_at_ms INTEGER")


def downgrade() -> None:
    op.execute("ALTER TABLE match_verification_work DROP COLUMN candidate_membership_verified_at_ms")
