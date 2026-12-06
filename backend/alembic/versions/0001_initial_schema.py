"""Initial schema

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-03

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0001_initial_schema"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "repositories",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("url", sa.String(length=500), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("owner", sa.String(length=200), nullable=False),
        sa.Column("default_branch", sa.String(length=100), nullable=True),
        sa.Column("local_path", sa.String(length=500), nullable=True),
        sa.Column("status", sa.String(length=50), nullable=True),
        sa.Column("progress_stage", sa.String(length=100), nullable=True),
        sa.Column("progress_percent", sa.Float(), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("analyzed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("stats", sa.JSON(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_repositories_id"), "repositories", ["id"], unique=False)
    op.create_index(op.f("ix_repositories_status"), "repositories", ["status"], unique=False)
    op.create_index(op.f("ix_repositories_url"), "repositories", ["url"], unique=True)

    op.create_table(
        "commits",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("repo_id", sa.Integer(), nullable=False),
        sa.Column("commit_hash", sa.String(length=64), nullable=False),
        sa.Column("author_name", sa.String(length=200), nullable=True),
        sa.Column("author_email", sa.String(length=200), nullable=True),
        sa.Column("committed_datetime", sa.DateTime(), nullable=False),
        sa.Column("message", sa.Text(), nullable=True),
        sa.Column("insertions", sa.Integer(), nullable=True),
        sa.Column("deletions", sa.Integer(), nullable=True),
        sa.Column("files_changed", sa.JSON(), nullable=True),
        sa.ForeignKeyConstraint(["repo_id"], ["repositories.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_commits_commit_hash"), "commits", ["commit_hash"], unique=False)
    op.create_index(op.f("ix_commits_id"), "commits", ["id"], unique=False)
    op.create_index(op.f("ix_commits_repo_id"), "commits", ["repo_id"], unique=False)

    op.create_table(
        "contributors",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("repo_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("email", sa.String(length=200), nullable=True),
        sa.Column("commit_count", sa.Integer(), nullable=True),
        sa.Column("lines_added", sa.Integer(), nullable=True),
        sa.Column("lines_deleted", sa.Integer(), nullable=True),
        sa.Column("ownership_percentage", sa.Float(), nullable=True),
        sa.Column("modules_owned", sa.JSON(), nullable=True),
        sa.Column("evidence", sa.JSON(), nullable=True),
        sa.ForeignKeyConstraint(["repo_id"], ["repositories.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_contributors_id"), "contributors", ["id"], unique=False)
    op.create_index(op.f("ix_contributors_repo_id"), "contributors", ["repo_id"], unique=False)

    op.create_table(
        "risk_fingerprints",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("repo_id", sa.Integer(), nullable=False),
        sa.Column("overall_score", sa.Float(), nullable=False),
        sa.Column("overall_level", sa.String(length=50), nullable=False),
        sa.Column("confidence", sa.String(length=50), nullable=True),
        sa.Column("dimensions", sa.JSON(), nullable=False),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["repo_id"], ["repositories.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("repo_id"),
    )
    op.create_index(op.f("ix_risk_fingerprints_id"), "risk_fingerprints", ["id"], unique=False)

    op.create_table(
        "change_impact_predictions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("repo_id", sa.Integer(), nullable=False),
        sa.Column("target_file", sa.String(length=500), nullable=False),
        sa.Column("risk_score", sa.Float(), nullable=False),
        sa.Column("risk_level", sa.String(length=50), nullable=False),
        sa.Column("confidence", sa.String(length=50), nullable=True),
        sa.Column("predicted_affected_files", sa.JSON(), nullable=False),
        sa.Column("predicted_affected_modules", sa.JSON(), nullable=False),
        sa.Column("estimated_change_scope", sa.String(length=50), nullable=False),
        sa.Column("historical_evidence", sa.JSON(), nullable=False),
        sa.Column("contributing_factors", sa.JSON(), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["repo_id"], ["repositories.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_change_impact_predictions_id"), "change_impact_predictions", ["id"], unique=False)
    op.create_index(op.f("ix_change_impact_predictions_repo_id"), "change_impact_predictions", ["repo_id"], unique=False)
    op.create_index(op.f("ix_change_impact_predictions_target_file"), "change_impact_predictions", ["target_file"], unique=False)

    op.create_table(
        "risk_timeline",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("repo_id", sa.Integer(), nullable=False),
        sa.Column("period", sa.String(length=50), nullable=False),
        sa.Column("commit_hash", sa.String(length=64), nullable=True),
        sa.Column("risk_score", sa.Float(), nullable=False),
        sa.Column("risk_delta", sa.Float(), nullable=True),
        sa.Column("contributing_events", sa.JSON(), nullable=True),
        sa.Column("root_cause_analysis", sa.JSON(), nullable=True),
        sa.Column("recorded_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["repo_id"], ["repositories.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_risk_timeline_id"), "risk_timeline", ["id"], unique=False)
    op.create_index(op.f("ix_risk_timeline_repo_id"), "risk_timeline", ["repo_id"], unique=False)

    op.create_table(
        "propagation_graphs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("repo_id", sa.Integer(), nullable=False),
        sa.Column("nodes", sa.JSON(), nullable=False),
        sa.Column("edges", sa.JSON(), nullable=False),
        sa.Column("blast_radius_summary", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["repo_id"], ["repositories.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("repo_id"),
    )
    op.create_index(op.f("ix_propagation_graphs_id"), "propagation_graphs", ["id"], unique=False)

    op.create_table(
        "fix_priorities",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("repo_id", sa.Integer(), nullable=False),
        sa.Column("rank", sa.Integer(), nullable=False),
        sa.Column("target_path", sa.String(length=500), nullable=False),
        sa.Column("priority", sa.String(length=50), nullable=False),
        sa.Column("risk_score", sa.Float(), nullable=False),
        sa.Column("evidence", sa.JSON(), nullable=False),
        sa.Column("contributing_signals", sa.JSON(), nullable=False),
        sa.Column("affected_components", sa.JSON(), nullable=False),
        sa.Column("recommended_investigation", sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(["repo_id"], ["repositories.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_fix_priorities_id"), "fix_priorities", ["id"], unique=False)
    op.create_index(op.f("ix_fix_priorities_repo_id"), "fix_priorities", ["repo_id"], unique=False)

    op.create_table(
        "contract_findings",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("repo_id", sa.Integer(), nullable=False),
        sa.Column("finding_type", sa.String(length=100), nullable=False),
        sa.Column("artifact_a", sa.String(length=200), nullable=False),
        sa.Column("artifact_b", sa.String(length=200), nullable=False),
        sa.Column("conflict", sa.Text(), nullable=False),
        sa.Column("evidence", sa.JSON(), nullable=False),
        sa.Column("severity", sa.String(length=50), nullable=True),
        sa.ForeignKeyConstraint(["repo_id"], ["repositories.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_contract_findings_id"), "contract_findings", ["id"], unique=False)
    op.create_index(op.f("ix_contract_findings_repo_id"), "contract_findings", ["repo_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_contract_findings_repo_id"), table_name="contract_findings")
    op.drop_index(op.f("ix_contract_findings_id"), table_name="contract_findings")
    op.drop_table("contract_findings")

    op.drop_index(op.f("ix_fix_priorities_repo_id"), table_name="fix_priorities")
    op.drop_index(op.f("ix_fix_priorities_id"), table_name="fix_priorities")
    op.drop_table("fix_priorities")

    op.drop_index(op.f("ix_propagation_graphs_id"), table_name="propagation_graphs")
    op.drop_table("propagation_graphs")

    op.drop_index(op.f("ix_risk_timeline_repo_id"), table_name="risk_timeline")
    op.drop_index(op.f("ix_risk_timeline_id"), table_name="risk_timeline")
    op.drop_table("risk_timeline")

    op.drop_index(op.f("ix_change_impact_predictions_target_file"), table_name="change_impact_predictions")
    op.drop_index(op.f("ix_change_impact_predictions_repo_id"), table_name="change_impact_predictions")
    op.drop_index(op.f("ix_change_impact_predictions_id"), table_name="change_impact_predictions")
    op.drop_table("change_impact_predictions")

    op.drop_index(op.f("ix_risk_fingerprints_id"), table_name="risk_fingerprints")
    op.drop_table("risk_fingerprints")

    op.drop_index(op.f("ix_contributors_repo_id"), table_name="contributors")
    op.drop_index(op.f("ix_contributors_id"), table_name="contributors")
    op.drop_table("contributors")

    op.drop_index(op.f("ix_commits_repo_id"), table_name="commits")
    op.drop_index(op.f("ix_commits_id"), table_name="commits")
    op.drop_index(op.f("ix_commits_commit_hash"), table_name="commits")
    op.drop_table("commits")

    op.drop_index(op.f("ix_repositories_url"), table_name="repositories")
    op.drop_index(op.f("ix_repositories_status"), table_name="repositories")
    op.drop_index(op.f("ix_repositories_id"), table_name="repositories")
    op.drop_table("repositories")
