from pathlib import Path
import subprocess
from unittest.mock import patch
import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.main import app
from app.models.findings import ChangeImpactRecord
from app.models.repository import Repository
from app.repository_mining.cloner import AnalysisTimeoutError, RepositoryCloner, SafeAnalysisError
from app.security import limiter
from app.services.pipeline import AnalysisPipeline
from app.static_analysis.language_detector import LanguageDetector

client = TestClient(app)


def test_url_validation_rejects_local_and_invalid_urls(test_db):
    invalid_inputs = [
        "/tmp/local-repo",
        "C:\\Users\\someone\\project",
        "http://github.com/pallets/flask",
        "git@github.com:pallets/flask.git",
        "https://gitlab.com/pallets/flask",
        "https://github.com/pallets/flask/issues",
        "https://github.com/pallets/..",
        "",
    ]
    for bad_url in invalid_inputs:
        resp = client.post("/api/repositories/analyze", json={"url": bad_url})
        assert resp.status_code == 422, f"Expected 422 for {bad_url!r}, got {resp.status_code}"


def test_url_normalization_prevents_duplicates_and_skips_concurrent_run(test_db):
    with patch.object(AnalysisPipeline, "execute") as mock_exec:
        r1 = client.post("/api/repositories/analyze", json={"url": "https://github.com/Pallets/Flask.git"})
        assert r1.status_code == 200
        data1 = r1.json()
        assert data1["url"] == "https://github.com/pallets/flask"
        assert data1["owner"] == "pallets"
        assert data1["name"] == "flask"
        assert mock_exec.call_count == 1

        # Variant URL should resolve to the exact same row and NOT trigger another run while pending
        r2 = client.post("/api/repositories/analyze", json={"url": "https://github.com/pallets/flask/"})
        assert r2.status_code == 200
        data2 = r2.json()
        assert data2["id"] == data1["id"]
        assert mock_exec.call_count == 1


def test_cors_allows_configured_origin_and_blocks_unknown(test_db):
    allowed = client.options(
        "/api/repositories",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert allowed.headers.get("access-control-allow-origin") == "http://localhost:5173"
    assert allowed.headers.get("access-control-allow-credentials") != "true"

    blocked = client.options(
        "/api/repositories",
        headers={
            "Origin": "https://evil.example.com",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert blocked.headers.get("access-control-allow-origin") is None


def test_rate_limit_on_analyze_endpoint(test_db, monkeypatch):
    monkeypatch.setattr(settings, "RATE_LIMIT_ANALYZE", "2/minute")
    limiter.reset()

    with patch.object(AnalysisPipeline, "execute"):
        r1 = client.post("/api/repositories/analyze", json={"url": "https://github.com/pallets/flask"})
        r2 = client.post("/api/repositories/analyze", json={"url": "https://github.com/psf/requests"})
        r3 = client.post("/api/repositories/analyze", json={"url": "https://github.com/fastapi/fastapi"})

    assert r1.status_code == 200
    assert r2.status_code == 200
    assert r3.status_code == 429


def test_optional_api_key_enforcement(test_db, monkeypatch):
    monkeypatch.setattr(settings, "API_KEY", "super-secret-token")

    with patch.object(AnalysisPipeline, "execute"):
        unauth = client.post("/api/repositories/analyze", json={"url": "https://github.com/pallets/flask"})
        assert unauth.status_code == 401

        wrong = client.post(
            "/api/repositories/analyze",
            json={"url": "https://github.com/pallets/flask"},
            headers={"X-API-Key": "wrong-token"},
        )
        assert wrong.status_code == 401

        ok = client.post(
            "/api/repositories/analyze",
            json={"url": "https://github.com/pallets/flask"},
            headers={"X-API-Key": "super-secret-token"},
        )
        assert ok.status_code == 200


def test_change_impact_unknown_file_returns_404(test_db):
    SessionLocal = test_db
    with SessionLocal() as db:
        repo = Repository(
            url="https://github.com/pallets/flask",
            name="flask",
            owner="pallets",
            status="completed",
            progress_stage="Completed",
            progress_percent=100.0,
        )
        db.add(repo)
        db.commit()
        db.refresh(repo)

        db.add(
            ChangeImpactRecord(
                repo_id=repo.id,
                target_file="src/flask/app.py",
                risk_score=62.5,
                risk_level="HIGH",
                confidence="HIGH",
                predicted_affected_files=["src/flask/helpers.py"],
                predicted_affected_modules=["src/flask"],
                estimated_change_scope="LOCAL",
                historical_evidence={"total_commits": 10},
                contributing_factors=["High modification frequency"],
                explanation="Valid prediction for app.py",
            )
        )
        db.commit()
        repo_id = repo.id

    ok_resp = client.post(
        f"/api/repositories/{repo_id}/change-impact",
        json={"target_file": "src/flask/app.py"},
    )
    assert ok_resp.status_code == 200
    assert ok_resp.json()["target_file"] == "src/flask/app.py"

    missing_resp = client.post(
        f"/api/repositories/{repo_id}/change-impact",
        json={"target_file": "does/not/exist.py"},
    )
    assert missing_resp.status_code == 404


def test_ownership_endpoint_excludes_contributor_emails(test_db):
    SessionLocal = test_db
    with SessionLocal() as db:
        repo = Repository(
            url="https://github.com/pallets/flask",
            name="flask",
            owner="pallets",
            status="completed",
            progress_stage="Completed",
            progress_percent=100.0,
            stats={
                "ownership": {
                    "overall_concentration_score": 70.0,
                    "socio_technical_risk_score": 65.0,
                    "concentration_level": "HIGH",
                    "socio_technical_level": "HIGH",
                    "formula_explanation": "HHI explanation",
                    "modules": [],
                    "contributors_summary": [
                        {
                            "name": "Alice",
                            "email": "alice@secret.org",
                            "contributor_id": "abc123def456",
                            "commit_count": 12,
                            "commit_percentage": 80.0,
                            "lines_added": 200,
                            "lines_deleted": 40,
                        }
                    ],
                }
            },
        )
        db.add(repo)
        db.commit()
        db.refresh(repo)
        repo_id = repo.id

    resp = client.get(f"/api/repositories/{repo_id}/ownership-risk")
    assert resp.status_code == 200
    body = resp.json()
    assert len(body["contributors_summary"]) == 1
    assert "email" not in body["contributors_summary"][0]
    assert body["contributors_summary"][0]["name"] == "Alice"
    assert body["contributors_summary"][0]["contributor_id"] == "abc123def456"


def test_delete_repository_removes_db_and_cloned_folder(test_db, tmp_path, monkeypatch):
    storage_dir = tmp_path / "repos"
    storage_dir.mkdir(parents=True, exist_ok=True)
    cloned_dir = storage_dir / "pallets_flask"
    cloned_dir.mkdir(parents=True, exist_ok=True)
    (cloned_dir / "README.md").write_text("# Flask", encoding="utf-8")

    monkeypatch.setattr(settings, "REPOS_STORAGE_DIR", str(storage_dir))

    SessionLocal = test_db
    with SessionLocal() as db:
        repo = Repository(
            url="https://github.com/pallets/flask",
            name="flask",
            owner="pallets",
            local_path=str(cloned_dir),
            status="completed",
            progress_stage="Completed",
            progress_percent=100.0,
        )
        db.add(repo)
        db.commit()
        db.refresh(repo)
        repo_id = repo.id

    del_resp = client.delete(f"/api/repositories/{repo_id}")
    assert del_resp.status_code == 200
    assert del_resp.json()["status"] == "deleted"
    assert not cloned_dir.exists()

    get_resp = client.get(f"/api/repositories/{repo_id}")
    assert get_resp.status_code == 404


def test_scanner_caps_file_count_and_skips_oversized_files(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "MAX_FILE_SIZE_BYTES", 50)
    monkeypatch.setattr(settings, "MAX_FILES_TO_SCAN", 2)

    (tmp_path / "small1.py").write_text("x = 1\n", encoding="utf-8")
    (tmp_path / "small2.py").write_text("y = 2\n", encoding="utf-8")
    (tmp_path / "small3.py").write_text("z = 3\n", encoding="utf-8")
    (tmp_path / "huge.py").write_text("a = 1\n" * 100, encoding="utf-8")

    res = LanguageDetector.analyze(str(tmp_path))
    scanned_paths = [f["path"] for f in res["files"]]
    assert "huge.py" not in scanned_paths
    assert len(scanned_paths) <= 2


def test_pipeline_error_message_does_not_leak_paths(test_db):
    SessionLocal = test_db
    with SessionLocal() as db:
        repo = Repository(
            url="https://github.com/pallets/flask",
            name="flask",
            owner="pallets",
            status="pending",
        )
        db.add(repo)
        db.commit()
        db.refresh(repo)
        repo_id = repo.id

        with patch.object(
            RepositoryCloner,
            "acquire_repository",
            side_effect=RuntimeError("Secret internal path C:\\Users\\admin\\secret_key"),
        ):
            AnalysisPipeline.execute(repo_id, db=db)

        db.refresh(repo)
        assert repo.status == "failed"
        assert "C:\\Users\\admin" not in (repo.error_message or "")
        assert "secret_key" not in (repo.error_message or "")


def test_cloner_handles_subprocess_timeout_and_clone_failure(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "REPOS_STORAGE_DIR", str(tmp_path))

    with patch(
        "app.repository_mining.cloner.subprocess.run",
        side_effect=subprocess.TimeoutExpired(cmd="git clone", timeout=5),
    ):
        with pytest.raises(AnalysisTimeoutError):
            RepositoryCloner.acquire_repository("https://github.com/pallets/flask")

    with patch(
        "app.repository_mining.cloner.subprocess.run",
        side_effect=subprocess.CalledProcessError(returncode=128, cmd="git clone", stderr="not found"),
    ):
        with pytest.raises(SafeAnalysisError):
            RepositoryCloner.acquire_repository("https://github.com/pallets/flask")


def test_clone_depth_defaults_to_500():
    from app.config import Settings
    assert Settings().CLONE_DEPTH == 500


def test_cached_clone_fetches_new_commits_from_remote(tmp_path, monkeypatch):
    storage_dir = tmp_path / "repos"
    storage_dir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(settings, "REPOS_STORAGE_DIR", str(storage_dir))

    cached = storage_dir / "pallets_flask"
    subprocess.run(["git", "init", "--initial-branch=main", str(cached)], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(cached), "config", "user.email", "dev@example.com"], check=True)
    subprocess.run(["git", "-C", str(cached), "config", "user.name", "Dev"], check=True)

    (cached / "app.py").write_text("x = 1\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(cached), "add", "app.py"], check=True)
    subprocess.run(["git", "-C", str(cached), "commit", "-m", "initial commit"], check=True, capture_output=True)
    sha1 = RepositoryCloner.get_head_sha(str(cached))

    # Create a newer commit on origin/main ref, then reset working tree back to sha1
    (cached / "app.py").write_text("x = 2\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(cached), "add", "app.py"], check=True)
    subprocess.run(["git", "-C", str(cached), "commit", "-m", "second commit"], check=True, capture_output=True)
    sha2 = RepositoryCloner.get_head_sha(str(cached))
    assert sha2 != sha1

    subprocess.run(["git", "-C", str(cached), "update-ref", "refs/remotes/origin/main", sha2], check=True)
    subprocess.run(["git", "-C", str(cached), "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/main"], check=True)
    subprocess.run(["git", "-C", str(cached), "reset", "--hard", sha1], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(cached), "remote", "add", "origin", "https://github.com/pallets/flask"], check=True)

    real_run = subprocess.run
    observed_cmds = []

    def fake_fetch_passthrough(cmd, *args, **kwargs):
        observed_cmds.append(cmd)
        if len(cmd) >= 4 and cmd[3] == "fetch":
            return subprocess.CompletedProcess(cmd, 0, "", "")
        if len(cmd) >= 5 and cmd[3] == "remote" and cmd[4] == "set-head":
            return subprocess.CompletedProcess(cmd, 0, "", "")
        return real_run(cmd, *args, **kwargs)

    with patch("app.repository_mining.cloner.subprocess.run", side_effect=fake_fetch_passthrough):
        local_path, owner, name, branch = RepositoryCloner.acquire_repository("https://github.com/pallets/flask")

    assert local_path == str(cached.resolve())
    assert owner == "pallets"
    assert name == "flask"
    assert branch == "main"
    assert RepositoryCloner.get_head_sha(local_path) == sha2
    assert any("fetch" in c and "--depth" in c and "500" in c for c in observed_cmds)


