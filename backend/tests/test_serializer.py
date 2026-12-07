import datetime
import types
import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.api.feature_serializers import (
    build_contract_consistency_response,
    build_evaluation_response,
    build_fix_priority_response,
    build_ownership_response,
    build_timeline_response,
    get_completed_repo,
    sanitize_contributors_summary,
)
from app.database import Base
from app.models.findings import RiskTimelineRecord
from app.models.repository import Repository


def test_sanitize_contributors_drops_email():
    sanitized = sanitize_contributors_summary([
        {"name": "Alice", "email": "alice@example.com", "contributor_id": "abc123", "commit_count": 5, "commit_percentage": 50.0}
    ])
    assert "email" not in sanitized[0]
    assert sanitized[0]["name"] == "Alice"
    assert sanitized[0]["commit_count"] == 5


def test_get_completed_repo_guards():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(bind=engine)
    db = SessionLocal()
    try:
        with pytest.raises(HTTPException) as not_found:
            get_completed_repo(999, db)
        assert not_found.value.status_code == 404

        pending = Repository(url="https://github.com/a/b", name="b", owner="a", status="analyzing")
        db.add(pending)
        db.commit()
        with pytest.raises(HTTPException) as not_ready:
            get_completed_repo(pending.id, db)
        assert not_ready.value.status_code == 400
    finally:
        db.close()


def test_build_timeline_and_table_serializers():
    repo = types.SimpleNamespace(
        id=7,
        stats={
            "ownership": {"overall_concentration_score": 42.0, "socio_technical_risk_score": 51.0, "contributors_summary": [{"name": "Dev", "email": "x@y.z", "commit_count": 3, "commit_percentage": 100.0}]},
            "ablation": {"is_experiment_valid": False, "sample_size": 4, "positive_labels": 1, "negative_labels": 3, "conclusion": "Small sample"},
            "contract_coverage": {
                "assessment": "PARTIAL",
                "artifacts_examined": ["README.md"],
                "artifacts_examined_count": 1,
                "contracts_checked": 1,
                "checks_passed": 0,
                "checks_failed": 1,
                "skipped_checks": [],
            },
        },
        contributors=[],
        fix_priorities=[
            types.SimpleNamespace(rank=1, target_path="app/main.py", priority="HIGH", risk_score=60.0, evidence=None, contributing_signals={}, affected_components=[], recommended_investigation="Add tests")
        ],
        contract_findings=[
            types.SimpleNamespace(id=1, finding_type="Mismatch", artifact_a="README.md", artifact_b="api.py", conflict="Missing route", evidence={}, severity="HIGH")
        ],
    )
    points = [
        RiskTimelineRecord(repo_id=7, period="2026-01", commit_hash="aaa", risk_score=20.0, risk_delta=0.0, contributing_events=["Init"], root_cause_analysis=[], recorded_at=datetime.datetime.now(datetime.timezone.utc)),
        RiskTimelineRecord(repo_id=7, period="2026-02", commit_hash="bbb", risk_score=40.0, risk_delta=20.0, contributing_events=["Burst"], root_cause_analysis=[], recorded_at=datetime.datetime.now(datetime.timezone.utc)),
    ]

    tl = build_timeline_response(repo, points)
    assert tl.overall_trend == "INCREASING"
    assert len(tl.significant_shifts) == 1

    own = build_ownership_response(repo)
    assert "email" not in own.contributors_summary[0]

    fp = build_fix_priority_response(repo)
    assert fp.items[0].remediation_effort == "MEDIUM"

    cc = build_contract_consistency_response(repo)
    assert cc.high_severity_count == 1

    ev = build_evaluation_response(repo)
    assert ev.sample_size == 4
