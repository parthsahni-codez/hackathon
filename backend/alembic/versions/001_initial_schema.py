"""Initial schema

Revision ID: 001
Revises:
Create Date: 2026-05-15
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "repositories",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("owner", sa.String(255), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("clone_url", sa.String(512), nullable=False),
        sa.Column("default_branch", sa.String(255)),
        sa.Column("source_url", sa.String(512)),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("now()")),
    )
    op.create_table(
        "sessions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("repository_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("repositories.id"), nullable=False),
        sa.Column("status", sa.String(50), nullable=False),
        sa.Column("celery_task_id", sa.String(255)),
        sa.Column("start_time", sa.DateTime(), server_default=sa.text("now()")),
        sa.Column("end_time", sa.DateTime()),
        sa.Column("base_commit_sha", sa.String(40)),
        sa.Column("branch_name", sa.String(255)),
        sa.Column("fork_owner", sa.String(255)),
        sa.Column("pr_url", sa.String(512)),
        sa.Column("error_message", sa.Text()),
        sa.Column("workspace_path", sa.String(512)),
        sa.Column("current_iteration", sa.Integer()),
        sa.Column("iteration_count", sa.Integer()),
    )
    op.create_table(
        "iterations",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("session_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("sessions.id"), nullable=False),
        sa.Column("iteration_number", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(50)),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("now()")),
    )
    op.create_table(
        "build_logs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("iteration_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("iterations.id")),
        sa.Column("command", sa.String(255)),
        sa.Column("exit_code", sa.Integer()),
        sa.Column("stdout", sa.Text()),
        sa.Column("stderr", sa.Text()),
        sa.Column("execution_time_ms", sa.Integer()),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("now()")),
    )
    op.create_table(
        "patches",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("iteration_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("iterations.id")),
        sa.Column("file_path", sa.String(255)),
        sa.Column("unified_diff", sa.Text()),
        sa.Column("status", sa.String(50)),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("now()")),
    )
    op.create_table(
        "agent_outputs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("iteration_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("iterations.id")),
        sa.Column("agent_name", sa.String(50)),
        sa.Column("prompt_tokens", sa.Integer()),
        sa.Column("completion_tokens", sa.Integer()),
        sa.Column("raw_response", postgresql.JSONB()),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("now()")),
    )


def downgrade() -> None:
    op.drop_table("agent_outputs")
    op.drop_table("patches")
    op.drop_table("build_logs")
    op.drop_table("iterations")
    op.drop_table("sessions")
    op.drop_table("repositories")
