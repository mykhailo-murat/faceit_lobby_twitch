"""Initialize migration history before adding application tables."""

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Record the initial empty schema."""


def downgrade() -> None:
    """Return to an unversioned schema."""
