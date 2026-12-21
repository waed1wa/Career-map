"""Reconcile the profile columns across the repository and the deployed database."""

from alembic import op

revision = "0007_profiles_compat"
down_revision = "0006_feedback"


def upgrade() -> None:
    # Production already has these columns (its historical revision 0005).
    # Clean databases from master do not. Keep all existing values.
    op.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS resume TEXT")
    op.execute("ALTER TABLE applications ADD COLUMN IF NOT EXISTS candidate JSONB")


def downgrade() -> None:
    # Cannot know whether columns predated this revision; dropping them risks data loss.
    raise RuntimeError("Restore a verified backup to reverse this compatibility migration.")
