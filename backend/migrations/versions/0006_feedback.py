"""Anonymous user feedback."""
import sqlalchemy as sa
from alembic import op

revision = "0006_feedback"
down_revision = "0004"


def upgrade() -> None:
    op.create_table(
        "feedback",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column("rating", sa.Integer(), nullable=False),
        sa.Column("ease", sa.String(10), nullable=False),
        sa.Column("useful", sa.String(12), nullable=False),
        sa.Column("kind", sa.String(10), nullable=False),
        sa.Column("comment", sa.String(1000), nullable=False),
        sa.CheckConstraint("rating BETWEEN 1 AND 5"),
        sa.CheckConstraint("ease IN ('yes','partial','no')"),
        sa.CheckConstraint("useful IN ('yes','partial','no','not_tried')"),
        sa.CheckConstraint("kind IN ('review','bug')"),
    )


def downgrade() -> None:
    op.drop_table("feedback")
