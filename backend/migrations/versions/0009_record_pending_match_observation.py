"""Record verified observations before publication and fence unknown recovery."""

from alembic import op

revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute('ALTER TABLE match_verification_work ADD COLUMN pending_observation TEXT')
    op.execute('ALTER TABLE match_verification_work ADD COLUMN recovery_pending INTEGER NOT NULL DEFAULT 0')
    op.execute('CREATE INDEX ix_match_verification_work_recovery_pending ON match_verification_work(recovery_pending)')


def downgrade() -> None:
    op.execute('DROP INDEX ix_match_verification_work_recovery_pending')
    op.execute('ALTER TABLE match_verification_work DROP COLUMN recovery_pending')
    op.execute('ALTER TABLE match_verification_work DROP COLUMN pending_observation')
