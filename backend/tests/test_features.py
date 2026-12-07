from datetime import datetime, timezone
from fastapi.testclient import TestClient

from app.main import app
from app.models.contributor import ContributorRecord
from app.models.findings import (
    ChangeImpactRecord,
    ContractFindingRecord,
    FixPriorityRecord,
    PropagationGraphRecord,
    RiskFingerprintRecord,
    RiskTimelineRecord,
)
from app.models.repository import Repository

client = TestClient(app)


def _seed_completed_repo(SessionLocal) -> int:
    with SessionLocal() as db:
        repo = Repository(
            url="https://github.com/acme/widget",
            name="widget",
            owner="acme",
            status="completed",
            progress_stage="Completed",
            progress_percent=100.0,
            stats={
                "total_files": 5,
                "source_files_count": 4,
                "total_loc": 200,
                "ablation": {
                    "is_experiment_valid": False,
                    "sample_size": 4,
                    "positive_labels": 1,
                    "negative_labels": 3,
                    "ablation_results": [],
                    "conclusion": "Insufficient files",
                },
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
        )
        db.add(repo)
        db.commit()
        db.refresh(repo)
        rid = repo.id

        db.add(RiskFingerprintRecord(
            repo_id=rid,
            overall_score=32.5,
            overall_level="MEDIUM",
            confidence="MEDIUM",
            dimensions={
                "structural": {
                    "name": "Structural Risk",
                    "score": 30.0,
                    "level": "MEDIUM",
                    "evidence": ["ok"],
                    "contributing_factors": ["Low branching"],
                    "responsible_components": ["app/main.py"],
                    "metrics": {},
                }
            },
            summary="Moderate risk.",
        ))
        db.add(RiskTimelineRecord(
            repo_id=rid,
            period="2026-11",
            commit_hash="abc12345",
            risk_score=32.5,
            risk_delta=0.0,
            contributing_events=["Initial baseline"],
            root_cause_analysis=[{"event_type": "Baseline", "description": "Initial", "association": "primary", "evidence": {}}],
            recorded_at=datetime.now(timezone.utc),
        ))
        db.add(PropagationGraphRecord(
            repo_id=rid,
            nodes=[{"id": "app/main.py", "name": "main.py", "path": "app/main.py", "type": "source_module", "risk_score": 30.0, "risk_level": "MEDIUM", "complexity": 4, "churn": 2, "direct_dependencies_count": 0, "direct_dependents_count": 0}],
            edges=[],
            blast_radius_summary=[],
        ))
        db.add(FixPriorityRecord(
            repo_id=rid,
            rank=1,
            target_path="app/main.py",
            priority="MEDIUM",
            risk_score=35.0,
            evidence={"loc": 50},
            contributing_signals={"defect_risk": 10.0},
            affected_components=["app"],
            recommended_investigation="Add tests",
        ))
        db.add(ContractFindingRecord(
            repo_id=rid,
            finding_type="API Endpoint Mismatch",
            artifact_a="README.md",
            artifact_b="app/main.py",
            conflict="Mismatch",
            evidence={"doc_endpoint": "GET /old"},
            severity="HIGH",
        ))
        db.add(ContributorRecord(
            repo_id=rid,
            name="Alice",
            email=None,
            commit_count=5,
            lines_added=100,
            lines_deleted=20,
            ownership_percentage=100.0,
            evidence={"contributor_id": "abc123"},
        ))
        db.add(ChangeImpactRecord(
            repo_id=rid,
            target_file="app/main.py",
            risk_score=30.0,
            risk_level="MEDIUM",
            confidence="MEDIUM",
            predicted_affected_files=[],
            predicted_affected_modules=[],
            estimated_change_scope="ISOLATED",
            historical_evidence={"total_commits": 3},
            contributing_factors=["Baseline"],
            explanation="Moderate impact.",
        ))
        db.commit()
        return rid


def test_features_endpoints_return_expected_schemas_and_guards(test_db):
    rid = _seed_completed_repo(test_db)

    assert client.get(f"/api/repositories/{rid}/risk-fingerprint").status_code == 200
    assert client.get(f"/api/repositories/{rid}/change-impact").status_code == 200
    assert client.post(f"/api/repositories/{rid}/change-impact", json={"target_file": "app/main.py"}).status_code == 200
    assert client.post(f"/api/repositories/{rid}/change-impact", json={"target_file": "   "}).status_code == 422
    assert client.post(f"/api/repositories/{rid}/change-impact", json={"target_file": "missing.py"}).status_code == 404
    assert client.get(f"/api/repositories/{rid}/risk-timeline").status_code == 200
    assert client.get(f"/api/repositories/{rid}/root-causes").json()["root_causes"][0]["period"] == "2026-11"
    assert client.get(f"/api/repositories/{rid}/ownership-risk").status_code == 200
    assert client.get(f"/api/repositories/{rid}/risk-graph").status_code == 200
    assert client.get(f"/api/repositories/{rid}/fix-priority").json()["items"][0]["rank"] == 1
    assert client.get(f"/api/repositories/{rid}/contract-consistency").json()["high_severity_count"] == 1
    assert client.get(f"/api/repositories/{rid}/evaluation").status_code == 200
    assert client.get(f"/api/repositories/{rid}/report").status_code == 200
    assert "risk_fingerprint" in client.get(f"/api/repositories/{rid}/report?format=json").json()
    assert client.get("/api/repositories/999999/risk-fingerprint").status_code == 404


def test_features_reject_incomplete_repo(test_db):
    with test_db() as db:
        pending = Repository(url="https://github.com/acme/pending", name="pending", owner="acme", status="analyzing")
        db.add(pending)
        db.commit()
        db.refresh(pending)
        pid = pending.id

    res = client.get(f"/api/repositories/{pid}/risk-fingerprint")
    assert res.status_code == 400
    assert "analyzing" in res.json()["detail"]
