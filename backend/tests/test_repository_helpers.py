import datetime
import types
import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.api.comparison_helpers import resolve_comparison_pair
from app.api.repository_analysis_helpers import (
    build_repo_detail_counts,
    prepare_repository_for_analysis,
)
from app.api.repository_helpers import enrich_repo_summary, get_repo_or_404
from app.database import Base
from app.models.repository import Repository
from app.models.snapshot import AnalysisSnapshot


def _make_session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    return sessionmaker(bind=engine)()


def test_repository_helpers_and_comparison_resolution():
    db = _make_session()
    try:
        with pytest.raises(HTTPException):
            get_repo_or_404(42, db)

        repo, early = prepare_repository_for_analysis("https://github.com/o/r", "o", "r", False, db)
        assert early is None
        assert repo.status == "pending"

        snap1 = AnalysisSnapshot(
            repo_id=repo.id, commit_sha="a" * 40, overall_score=30.0, overall_level="MEDIUM",
            dimension_scores={}, file_signals=[], fix_priorities=[], contract_findings=[], totals={},
        )
        snap2 = AnalysisSnapshot(
            repo_id=repo.id, commit_sha="b" * 40, overall_score=24.0, overall_level="LOW",
            dimension_scores={}, file_signals=[], fix_priorities=[], contract_findings=[], totals={},
        )
        db.add_all([snap1, snap2])
        db.commit()

        from_s, to_s, fallback = resolve_comparison_pair(repo, [snap2, snap1], None, None)
        assert fallback is None
        assert from_s.id == snap1.id and to_s.id == snap2.id

        repo.status = "completed"
        summary = enrich_repo_summary(repo)
        assert summary.snapshot_count == 2
        assert summary.analysis_outcome == "comparison_ready"

        counts = build_repo_detail_counts(types.SimpleNamespace(
            fix_priorities=[types.SimpleNamespace(priority="CRITICAL"), types.SimpleNamespace(priority="HIGH")],
            contract_findings=[1],
            contributors=[types.SimpleNamespace(ownership_percentage=70.0)],
        ))
        assert counts == {"critical": 1, "high": 2, "contracts": 1, "ownership": 1}
    finally:
        db.close()
