import subprocess
from unittest.mock import patch
from fastapi.testclient import TestClient

from app.config import settings
from app.main import app
from app.models.repository import Repository
from app.models.snapshot import AnalysisSnapshot
from app.repository_mining.cloner import RepositoryCloner
from app.services.comparison import ComparisonService, DIMENSION_WEIGHTS, MAX_SNAPSHOTS_PER_REPO, VERDICT_THRESHOLD
from app.services.pipeline import AnalysisPipeline

client = TestClient(app)


def _dims_dict(scores: dict[str, float]) -> dict[str, dict]:
    names = {
        "structural": "Structural Risk",
        "defect": "Defect Risk",
        "technical_debt": "Technical Debt Risk",
        "test": "Test Risk",
        "change_volatility": "Change Volatility",
        "dependency": "Dependency Risk",
        "socio_technical": "Socio-Technical Risk",
    }
    return {
        k: {"name": names[k], "score": float(scores[k]), "level": "HIGH" if scores[k] >= 50 else "LOW"}
        for k in names
    }


def _weighted_overall(scores: dict[str, float]) -> float:
    return round(sum(scores[k] * DIMENSION_WEIGHTS[k] for k in DIMENSION_WEIGHTS), 1)


def _make_snapshot(
    db,
    repo_id: int,
    sha: str,
    scores: dict[str, float],
    file_signals: list[dict] | None = None,
    fix_priorities: list[dict] | None = None,
    contract_findings: list[dict] | None = None,
) -> AnalysisSnapshot:
    overall = _weighted_overall(scores)
    snap = AnalysisSnapshot(
        repo_id=repo_id,
        commit_sha=sha,
        overall_score=overall,
        overall_level="HIGH" if overall >= 50 else "LOW",
        dimension_scores=_dims_dict(scores),
        file_signals=file_signals or [],
        fix_priorities=fix_priorities or [],
        contract_findings=contract_findings or [],
        ownership_concentration=42.0,
        totals={"files": 10, "source_files": 8, "loc": 500, "source_loc": 400, "commits": 25, "contributors": 3},
    )
    db.add(snap)
    db.commit()
    db.refresh(snap)
    return snap


def test_comparison_verdicts_and_weighted_contributions(test_db):
    SessionLocal = test_db
    base_scores = {
        "structural": 40.0,
        "defect": 45.0,
        "technical_debt": 35.0,
        "test": 60.0,
        "change_volatility": 30.0,
        "dependency": 25.0,
        "socio_technical": 50.0,
    }
    # 1. Decreased (>= 2.0 drop)
    improved_scores = {
        "structural": 30.0,
        "defect": 45.0,
        "technical_debt": 25.0,
        "test": 20.0,
        "change_volatility": 30.0,
        "dependency": 25.0,
        "socio_technical": 50.0,
    }
    # 2. Increased (>= 2.0 rise)
    worse_scores = {
        "structural": 70.0,
        "defect": 65.0,
        "technical_debt": 55.0,
        "test": 75.0,
        "change_volatility": 55.0,
        "dependency": 40.0,
        "socio_technical": 60.0,
    }
    # 3. Unchanged (< 2.0 shift)
    tiny_shift_scores = {
        **base_scores,
        "structural": 41.0,
        "test": 59.0,
    }

    with SessionLocal() as db:
        repo = Repository(url="https://github.com/tiangolo/typer", name="typer", owner="tiangolo", status="completed")
        db.add(repo)
        db.commit()
        db.refresh(repo)

        s_base = _make_snapshot(db, repo.id, "a" * 40, base_scores)
        s_dec = _make_snapshot(db, repo.id, "b" * 40, improved_scores)
        s_inc = _make_snapshot(db, repo.id, "c" * 40, worse_scores)
        s_same = _make_snapshot(db, repo.id, "d" * 40, tiny_shift_scores)

        comp_dec = ComparisonService.compare_snapshots(repo, s_base, s_dec)
        assert comp_dec.verdict == "Risk decreased"
        assert comp_dec.overall_delta <= -VERDICT_THRESHOLD
        assert abs(comp_dec.contributions_sum - comp_dec.overall_delta) <= 0.15
        assert comp_dec.code_state_verdict is not None
        assert comp_dec.code_state_verdict.verdict == "Risk decreased"
        assert comp_dec.history_people_verdict is not None
        assert "Bug-fix commits" in (comp_dec.history_people_verdict.note or "")

        comp_inc = ComparisonService.compare_snapshots(repo, s_base, s_inc)
        assert comp_inc.verdict == "Risk increased"
        assert comp_inc.overall_delta >= VERDICT_THRESHOLD
        assert abs(comp_inc.contributions_sum - comp_inc.overall_delta) <= 0.15

        comp_same = ComparisonService.compare_snapshots(repo, s_base, s_same)
        assert comp_same.verdict == "No meaningful change"
        assert abs(comp_same.overall_delta) < VERDICT_THRESHOLD
        assert abs(comp_same.contributions_sum - comp_same.overall_delta) <= 0.15


def test_comparison_file_fix_contract_deltas_and_git_range_local_repo(test_db, tmp_path):
    repo_dir = tmp_path / "local_git_repo"
    subprocess.run(["git", "init", "--initial-branch=main", str(repo_dir)], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(repo_dir), "config", "user.email", "alice@private.example"], check=True)
    subprocess.run(["git", "-C", str(repo_dir), "config", "user.name", "Alice"], check=True)

    (repo_dir / "auth.py").write_text("def login():\n    return True\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(repo_dir), "add", "auth.py"], check=True)
    subprocess.run(["git", "-C", str(repo_dir), "commit", "-m", "initial baseline"], check=True, capture_output=True)
    sha_from = RepositoryCloner.get_head_sha(str(repo_dir))

    (repo_dir / "auth.py").write_text("def login(x):\n    if x:\n        return True\n    return False\n", encoding="utf-8")
    (repo_dir / "test_auth.py").write_text("def test_login():\n    assert True\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(repo_dir), "add", "."], check=True)
    subprocess.run(["git", "-C", str(repo_dir), "commit", "-m", "add login validation"], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(repo_dir), "config", "user.name", "Bob"], check=True)
    subprocess.run(["git", "-C", str(repo_dir), "config", "user.email", "bob@private.example"], check=True)
    (repo_dir / "routes.py").write_text("def home():\n    return 'ok'\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(repo_dir), "add", "routes.py"], check=True)
    subprocess.run(["git", "-C", str(repo_dir), "commit", "-m", "fix: route handler"], check=True, capture_output=True)
    sha_to = RepositoryCloner.get_head_sha(str(repo_dir))

    scores_before = {
        "structural": 50.0, "defect": 40.0, "technical_debt": 45.0,
        "test": 70.0, "change_volatility": 35.0, "dependency": 20.0, "socio_technical": 60.0,
    }
    scores_after = {
        "structural": 42.0, "defect": 46.0, "technical_debt": 35.0,
        "test": 25.0, "change_volatility": 40.0, "dependency": 20.0, "socio_technical": 45.0,
    }

    SessionLocal = test_db
    with SessionLocal() as db:
        repo = Repository(
            url="https://github.com/example/sample",
            name="sample",
            owner="example",
            local_path=str(repo_dir),
            status="completed",
        )
        db.add(repo)
        db.commit()
        db.refresh(repo)

        s1 = _make_snapshot(
            db, repo.id, sha_from, scores_before,
            file_signals=[
                {"path": "auth.py", "fix_priority_score": 72.0, "intrinsic_risk": 60.0, "complexity": 12, "commit_count": 4, "bug_fix_count": 1, "has_test": False, "top_owner_share": 85.0},
                {"path": "routes.py", "fix_priority_score": 30.0, "intrinsic_risk": 25.0, "complexity": 4, "commit_count": 2, "bug_fix_count": 0, "has_test": True, "top_owner_share": 50.0},
            ],
            fix_priorities=[
                {"rank": 1, "target_path": "auth.py", "priority": "CRITICAL", "risk_score": 72.0},
                {"rank": 2, "target_path": "routes.py", "priority": "MEDIUM", "risk_score": 30.0},
            ],
            contract_findings=[
                {"finding_type": "API Endpoint Mismatch", "severity": "HIGH", "artifact_a": "README.md", "artifact_b": "routes.py", "message": "Old mismatch"},
            ],
        )
        s2 = _make_snapshot(
            db, repo.id, sha_to, scores_after,
            file_signals=[
                {"path": "auth.py", "fix_priority_score": 40.0, "intrinsic_risk": 35.0, "complexity": 6, "commit_count": 5, "bug_fix_count": 1, "has_test": True, "top_owner_share": 60.0},
                {"path": "routes.py", "fix_priority_score": 52.0, "intrinsic_risk": 44.0, "complexity": 10, "commit_count": 5, "bug_fix_count": 2, "has_test": True, "top_owner_share": 50.0},
            ],
            fix_priorities=[
                {"rank": 1, "target_path": "routes.py", "priority": "HIGH", "risk_score": 52.0},
                {"rank": 2, "target_path": "auth.py", "priority": "MEDIUM", "risk_score": 40.0},
                {"rank": 3, "target_path": "new_worker.py", "priority": "MEDIUM", "risk_score": 35.0},
            ],
            contract_findings=[
                {"finding_type": "Missing Configuration Contract", "severity": "MEDIUM", "artifact_a": "README.md", "artifact_b": ".env.example", "message": "New config gap"},
            ],
        )

        comp = ComparisonService.compare_snapshots(repo, s1, s2)
        assert comp.top_files_fell[0].path == "auth.py"
        assert "test file now exists" in comp.top_files_fell[0].signal_changes
        assert comp.top_files_risen[0].path == "routes.py"
        assert any("complexity +6" in c for c in comp.top_files_risen[0].signal_changes)
        assert any("2 new bug-fix commits" in c for c in comp.top_files_risen[0].signal_changes)

        assert [x.target_path for x in comp.fix_priority_changes.resolved] == ["auth.py"]
        assert [x.target_path for x in comp.fix_priority_changes.new] == ["new_worker.py"]
        assert [x.target_path for x in comp.fix_priority_changes.still_open] == ["routes.py"]

        assert len(comp.contract_changes.resolved) == 1
        assert len(comp.contract_changes.newly_introduced) == 1

        assert comp.git_changes is not None
        assert comp.git_changes.git_available is True
        assert comp.git_changes.commit_count == 2
        assert comp.git_changes.authors_count == 2
        assert set(comp.git_changes.author_names) == {"Alice", "Bob"}
        assert comp.git_changes.files_changed_count == 3
        assert len(comp.git_changes.commits) == 2
        assert "private.example" not in comp.model_dump_json()

        # Unreachable commit fallback (force push / shallow cutoff)
        s_unreachable = _make_snapshot(db, repo.id, "f" * 40, scores_before)
        comp_fallback = ComparisonService.compare_snapshots(repo, s_unreachable, s2)
        assert comp_fallback.git_changes is not None
        assert comp_fallback.git_changes.git_available is False
        assert "snapshot-only comparison" in (comp_fallback.git_changes.note or "").lower()


def test_history_and_compare_endpoints_and_same_commit_detection(test_db):
    SessionLocal = test_db
    scores1 = {
        "structural": 55.0, "defect": 50.0, "technical_debt": 50.0,
        "test": 65.0, "change_volatility": 40.0, "dependency": 30.0, "socio_technical": 40.0,
    }
    scores2 = {
        "structural": 35.0, "defect": 45.0, "technical_debt": 35.0,
        "test": 25.0, "change_volatility": 35.0, "dependency": 25.0, "socio_technical": 35.0,
    }

    with SessionLocal() as db:
        repo = Repository(
            url="https://github.com/tiangolo/typer",
            name="typer",
            owner="tiangolo",
            status="completed",
            progress_stage="Completed",
            progress_percent=100.0,
        )
        db.add(repo)
        db.commit()
        db.refresh(repo)
        repo_id = repo.id
        s1 = _make_snapshot(db, repo_id, "1" * 40, scores1)

    # Single snapshot -> friendly message on /compare & Baseline saved outcome on GET /repositories/{id}
    detail_one = client.get(f"/api/repositories/{repo_id}")
    assert detail_one.status_code == 200
    assert detail_one.json()["analysis_outcome"] == "baseline_saved"
    assert "Baseline saved" in detail_one.json()["outcome_message"]

    comp_one = client.get(f"/api/repositories/{repo_id}/compare")
    assert comp_one.status_code == 200
    assert comp_one.json()["has_comparison"] is False
    assert "Baseline saved" in comp_one.json()["summary"]

    # Same HEAD commit -> no new analysis queued
    with (
        patch.object(RepositoryCloner, "acquire_repository", return_value=("/tmp/typer", "tiangolo", "typer", "main")),
        patch.object(RepositoryCloner, "get_head_sha", return_value="1" * 40),
        patch.object(AnalysisPipeline, "execute") as mock_exec,
    ):
        same_resp = client.post("/api/repositories/analyze", json={"url": "https://github.com/tiangolo/typer"})
        assert same_resp.status_code == 200
        assert same_resp.json()["analysis_outcome"] == "unchanged_head"
        assert same_resp.json()["outcome_message"] == "No new commits since your last analysis"
        assert mock_exec.call_count == 0

        # Force re-analyze queues pipeline even when commit is unchanged
        force_resp = client.post("/api/repositories/analyze", json={"url": "https://github.com/tiangolo/typer", "force": True})
        assert force_resp.status_code == 200
        assert force_resp.json()["status"] == "pending"
        assert mock_exec.call_count == 1

    # Add second snapshot and test /history and /compare?from=&to=
    with SessionLocal() as db:
        s2 = _make_snapshot(db, repo_id, "2" * 40, scores2)
        s2_id = s2.id

    hist_resp = client.get(f"/api/repositories/{repo_id}/history")
    assert hist_resp.status_code == 200
    assert hist_resp.json()["snapshot_count"] == 2

    comp_resp = client.get(f"/api/repositories/{repo_id}/compare?from={s1.id}&to={s2_id}")
    assert comp_resp.status_code == 200
    body = comp_resp.json()
    assert body["has_comparison"] is True
    assert body["verdict"] == "Risk decreased"
    assert len(body["dimensions"]) == 7


def test_snapshot_pruning_keeps_latest_20(test_db):
    SessionLocal = test_db
    scores = {
        "structural": 30.0, "defect": 30.0, "technical_debt": 30.0,
        "test": 30.0, "change_volatility": 30.0, "dependency": 30.0, "socio_technical": 30.0,
    }
    from app.services.comparison import save_snapshot_and_prune

    with SessionLocal() as db:
        repo = Repository(url="https://github.com/tiangolo/sqlmodel", name="sqlmodel", owner="tiangolo", status="completed")
        db.add(repo)
        db.commit()
        db.refresh(repo)

        for i in range(25):
            save_snapshot_and_prune(
                db=db,
                repo_id=repo.id,
                commit_sha=f"{i:040x}",
                fingerprint={"overall_score": 30.0, "overall_level": "MEDIUM", "dimensions": _dims_dict(scores)},
                file_signals=[],
                fix_priorities=[],
                contract_data={"findings": []},
                ownership_data={"overall_concentration_score": 25.0, "contributors_summary": []},
                lang_data={"total_files": 5, "source_files_count": 4, "total_loc": 100, "source_loc": 80},
                git_data={"total_commits": 10},
            )
            db.commit()

        count = db.query(AnalysisSnapshot).filter(AnalysisSnapshot.repo_id == repo.id).count()
        assert count == MAX_SNAPSHOTS_PER_REPO


def test_history_and_compare_respect_api_key(test_db, monkeypatch):
    monkeypatch.setattr(settings, "API_KEY", "compare-secret")
    SessionLocal = test_db
    with SessionLocal() as db:
        repo = Repository(url="https://github.com/tiangolo/typer", name="typer", owner="tiangolo", status="completed")
        db.add(repo)
        db.commit()
        db.refresh(repo)
        repo_id = repo.id

    assert client.get(f"/api/repositories/{repo_id}/history").status_code == 401
    assert client.get(f"/api/repositories/{repo_id}/compare").status_code == 401
    assert client.get(f"/api/repositories/{repo_id}/history", headers={"X-API-Key": "compare-secret"}).status_code == 200


def test_failed_analysis_does_not_create_snapshot(test_db):
    SessionLocal = test_db
    with SessionLocal() as db:
        repo = Repository(
            url="https://github.com/tiangolo/typer",
            name="typer",
            owner="tiangolo",
            status="pending",
        )
        db.add(repo)
        db.commit()
        db.refresh(repo)
        repo_id = repo.id

        with patch.object(
            RepositoryCloner,
            "acquire_repository",
            side_effect=RuntimeError("boom"),
        ):
            AnalysisPipeline.execute(repo_id, db=db)

        assert db.query(AnalysisSnapshot).filter(AnalysisSnapshot.repo_id == repo_id).count() == 0


def test_fast_git_miner_extracts_commits_churn_and_hashes_emails(tmp_path):
    import json
    import subprocess
    from app.repository_mining.git_miner import GitHistoryMiner

    repo_dir = tmp_path / "sample_repo"
    repo_dir.mkdir()

    def git(*args, author_name="Alice", author_email="alice@secret.test"):
        env = {
            "GIT_AUTHOR_NAME": author_name,
            "GIT_AUTHOR_EMAIL": author_email,
            "GIT_COMMITTER_NAME": author_name,
            "GIT_COMMITTER_EMAIL": author_email,
            "PATH": __import__("os").environ.get("PATH", ""),
        }
        subprocess.run(["git", "-C", str(repo_dir), *args], check=True, capture_output=True, env=env)

    git("init")
    (repo_dir / "a.py").write_text("x = 1\n", encoding="utf-8")
    (repo_dir / "b.py").write_text("y = 2\n", encoding="utf-8")
    git("add", "a.py", "b.py")
    git("commit", "-m", "feat: initial commit")

    (repo_dir / "a.py").write_text("x = 1\nz = 3\n", encoding="utf-8")
    git("add", "a.py")
    git("commit", "-m", "fix: crash on startup closes #12", author_name="Bob", author_email="bob@secret.test")

    (repo_dir / "a.py").write_text("x = 2\nz = 3\n", encoding="utf-8")
    git("add", "a.py")
    git("commit", "-m", "refactor: simplify core module")

    result = GitHistoryMiner(str(repo_dir), max_commits=50).mine()

    assert result["total_commits"] == 3
    assert result["commits"][0]["message"] == "refactor: simplify core module"
    assert result["commits"][1]["is_defect_fix"] is True
    assert result["commits"][1]["has_issue_ref"] is True
    assert result["defect_classification_summary"]["verified_issue_fixes_count"] == 1
    assert len(result["refactor_commits"]) == 1
    assert result["file_churn"]["a.py"]["commits"] == 3
    assert result["file_churn"]["a.py"]["defect_fixes"] == 1
    assert result["co_change_counts"]["a.py"]["b.py"] == 1
    assert len(result["author_stats"]) == 2
    serialized = json.dumps(result)
    assert "alice@secret.test" not in serialized
    assert "bob@secret.test" not in serialized


def test_stale_pending_repo_recovers_while_active_run_blocks(test_db):
    SessionLocal = test_db
    with SessionLocal() as db:
        repo = Repository(
            url="https://github.com/tiangolo/sqlmodel",
            name="sqlmodel",
            owner="tiangolo",
            status="pending",
            progress_stage="Queued",
            progress_percent=0.0,
        )
        db.add(repo)
        db.commit()
        db.refresh(repo)
        repo_id = repo.id

    with AnalysisPipeline._runs_lock:
        AnalysisPipeline._active_repo_ids.clear()
        AnalysisPipeline._queued_runs.clear()

    # Stale DB pending state (not in active runs) should re-queue execution
    with patch.object(AnalysisPipeline, "execute") as mock_exec:
        resp = client.post("/api/repositories/analyze", json={"url": "https://github.com/tiangolo/sqlmodel"})
        assert resp.status_code == 200
        assert mock_exec.call_count == 1

    # While actively queued/running, duplicate request must be blocked
    with AnalysisPipeline._runs_lock:
        AnalysisPipeline._active_repo_ids.add(repo_id)
    try:
        with patch.object(AnalysisPipeline, "execute") as mock_exec:
            blocked = client.post("/api/repositories/analyze", json={"url": "https://github.com/tiangolo/sqlmodel"})
            assert blocked.status_code == 200
            assert blocked.json()["analysis_outcome"] == "queued"
            assert "already queued or running" in blocked.json()["outcome_message"].lower()
            assert mock_exec.call_count == 0
    finally:
        with AnalysisPipeline._runs_lock:
            AnalysisPipeline._active_repo_ids.clear()
            AnalysisPipeline._queued_runs.clear()
