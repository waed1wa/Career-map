"""Проекты и заявки (таблицы projects и applications из ER-диаграммы).

Срок ответа deadline_at храним отдельной колонкой: по ней планировщик раз в час ищет
просроченные заявки, а считать срок в запросе дороже.

Revision ID: 0003
Revises: 0002
"""

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "projects",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("organizer_id", sa.Uuid(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("title", sa.String(120), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("skills", sa.ARRAY(sa.String(50)), nullable=False),
        sa.Column("is_open", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("projects_open_created", "projects", ["is_open", "created_at"])
    op.create_table(
        "applications",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("student_id", sa.Uuid(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("project_id", sa.Uuid(), sa.ForeignKey("projects.id"), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("deadline_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("reject_reason", sa.Text(), nullable=True),
        sa.Column("reminder_sent", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.UniqueConstraint("student_id", "project_id", name="applications_one_per_project"),
        sa.CheckConstraint(
            "status IN ('submitted', 'accepted', 'rejected', 'expired')", name="applications_status_check"
        ),
        sa.CheckConstraint(
            "status <> 'rejected' OR reject_reason IS NOT NULL", name="applications_reject_reason_check"
        ),
    )
    op.create_index("applications_status_deadline", "applications", ["status", "deadline_at"])


def downgrade() -> None:
    op.drop_table("applications")
    op.drop_table("projects")
