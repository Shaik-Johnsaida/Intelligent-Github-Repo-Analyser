"""Add analysis_snapshots table

Revision ID: 0002_analysis_snapshots
Revises: 0001_initial_schema
Create Date: 2026-12-05

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0002_analysis_snapshots"
down_revision: Union[str, Sequence[str], None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "analysis_snapshots",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("repo_id", sa.Integer(), nullable=False),
        sa.Column("commit_sha", sa.String(length=64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("overall_score", sa.Float(), nullable=False),
        sa.Column("overall_level", sa.String(length=50), nullable=False),
        sa.Column("dimension_scores", sa.JSON(), nullable=False),
        sa.Column("file_signals", sa.JSON(), nullable=False),
        sa.Column("fix_priorities", sa.JSON(), nullable=False),
        sa.Column("contract_findings", sa.JSON(), nullable=False),
        sa.Column("ownership_concentration", sa.Float(), nullable=False),
        sa.Column("totals", sa.JSON(), nullable=False),
        sa.ForeignKeyConstraint(["repo_id"], ["repositories.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_analysis_snapshots_commit_sha"), "analysis_snapshots", ["commit_sha"], unique=False)
    op.create_index(op.f("ix_analysis_snapshots_created_at"), "analysis_snapshots", ["created_at"], unique=False)
    op.create_index(op.f("ix_analysis_snapshots_id"), "analysis_snapshots", ["id"], unique=False)
    op.create_index(op.f("ix_analysis_snapshots_repo_id"), "analysis_snapshots", ["repo_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_analysis_snapshots_repo_id"), table_name="analysis_snapshots")
    op.drop_index(op.f("ix_analysis_snapshots_id"), table_name="analysis_snapshots")
    op.drop_index(op.f("ix_analysis_snapshots_created_at"), table_name="analysis_snapshots")
    op.drop_index(op.f("ix_analysis_snapshots_commit_sha"), table_name="analysis_snapshots")
    op.drop_table("analysis_snapshots")
