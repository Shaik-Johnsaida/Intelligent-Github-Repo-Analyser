import os
import subprocess
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.config import settings
from app.database import Base, get_db
from app.main import app


client = TestClient(app)


def _git(cwd, *args, author="Alice", email="alice@example.org"):
    env = {
        **os.environ,
        "GIT_AUTHOR_NAME": author,
        "GIT_AUTHOR_EMAIL": email,
        "GIT_COMMITTER_NAME": author,
        "GIT_COMMITTER_EMAIL": email,
    }
    return subprocess.run(
        ["git", "-C", str(cwd), *args],
        check=True,
        capture_output=True,
        text=True,
        env=env,
    )


def _create_real_local_repo(repo_dir):
    repo_dir.mkdir(parents=True, exist_ok=True)
    _git(repo_dir, "init", "--initial-branch=main")

    (repo_dir / "app").mkdir()
    (repo_dir / "tests").mkdir()
    (repo_dir / "app" / "__init__.py").write_text("", encoding="utf-8")
    (repo_dir / "app" / "main.py").write_text(
        'from fastapi import FastAPI\nfrom app.service import compute_risk\n\napp = FastAPI()\n\n@app.get("/items")\ndef list_items(n: int = 3):\n    return {"value": compute_risk(n)}\n',
        encoding="utf-8",
    )
    (repo_dir / "app" / "service.py").write_text(
        "def compute_risk(x: int) -> int:\n    if x < 0:\n        return 0\n    if x > 10:\n        return x * 2\n    return x + 1\n",
        encoding="utf-8",
    )
    (repo_dir / "tests" / "test_service.py").write_text(
        "from app.service import compute_risk\n\ndef test_compute_risk():\n    assert compute_risk(5) == 6\n",
        encoding="utf-8",
    )
    (repo_dir / "requirements.txt").write_text("fastapi==0.115.0\n", encoding="utf-8")
    (repo_dir / ".env.example").write_text("APP_ENV=dev\n", encoding="utf-8")
    (repo_dir / "README.md").write_text("# Demo App\n\nEndpoint: `GET /items`\n", encoding="utf-8")

    _git(repo_dir, "add", ".")
    _git(repo_dir, "commit", "-m", "feat: initial fastapi service")

    (repo_dir / "app" / "service.py").write_text(
        "def compute_risk(x: int) -> int:\n    if x < 0:\n        return 0\n    if x > 10:\n        for i in range(3):\n            if i == x:\n                return i\n        return x * 2\n    return x + 1\n",
        encoding="utf-8",
    )
    _git(repo_dir, "add", "app/service.py")
    _git(repo_dir, "commit", "-m", "fix: handle boundary condition #7", author="Bob", email="bob@private.dev")
    return repo_dir


@pytest.fixture()
def isolated_env(tmp_path, monkeypatch):
    db_file = tmp_path / "e2e_test.db"
    repos_dir = tmp_path / "repos"
    repos_dir.mkdir()
    engine = create_engine(f"sqlite:///{db_file}", connect_args={"check_same_thread": False})
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    monkeypatch.setattr(settings, "REPOS_STORAGE_DIR", str(repos_dir))
    monkeypatch.setattr("app.services.pipeline.SessionLocal", TestingSessionLocal)
    monkeypatch.setattr(settings, "RATE_LIMIT_ANALYZE", "100/minute")
    yield repos_dir
    app.dependency_overrides.clear()
    engine.dispose()


def test_genuine_full_repository_lifecycle_e2e(isolated_env):
    repo_dir = _create_real_local_repo(isolated_env / "acme_demo-app")
    fake_url = "https://github.com/acme/demo-app"

    with patch(
        "app.repository_mining.cloner.RepositoryCloner.acquire_repository",
        return_value=(str(repo_dir), "acme", "demo-app", "main"),
    ):
        # 1. Submit repository -> runs real pipeline end-to-end
        res = client.post("/api/repositories/analyze", json={"url": fake_url})
        assert res.status_code == 200
        repo_id = res.json()["id"]

        detail = client.get(f"/api/repositories/{repo_id}")
        assert detail.status_code == 200
        d = detail.json()
        assert d["status"] == "completed"
        assert d["snapshot_count"] == 1
        assert d["analysis_outcome"] == "baseline_saved"
        assert d["stats"]["total_commits"] == 2
        assert d["stats"]["total_contributors"] == 2

        # 2. Verify all 7 feature endpoints + evaluation + reports + 404 change-impact guard
        fp = client.get(f"/api/repositories/{repo_id}/risk-fingerprint")
        assert fp.status_code == 200
        assert len(fp.json()["dimensions"]) == 7

        ci_list = client.get(f"/api/repositories/{repo_id}/change-impact")
        assert ci_list.status_code == 200
        assert len(ci_list.json()) >= 1

        ci_hit = client.post(
            f"/api/repositories/{repo_id}/change-impact",
            json={"target_file": "app/service.py"},
        )
        assert ci_hit.status_code == 200
        assert ci_hit.json()["target_file"] == "app/service.py"

        ci_miss = client.post(
            f"/api/repositories/{repo_id}/change-impact",
            json={"target_file": "does/not/exist.py"},
        )
        assert ci_miss.status_code == 404

        timeline = client.get(f"/api/repositories/{repo_id}/risk-timeline")
        assert timeline.status_code == 200
        assert len(timeline.json()["timeline"]) >= 1

        causes = client.get(f"/api/repositories/{repo_id}/root-causes")
        assert causes.status_code == 200

        ownership = client.get(f"/api/repositories/{repo_id}/ownership-risk")
        assert ownership.status_code == 200
        assert "alice@example.org" not in ownership.text
        assert "bob@private.dev" not in ownership.text

        graph = client.get(f"/api/repositories/{repo_id}/risk-graph")
        assert graph.status_code == 200
        assert len(graph.json()["nodes"]) >= 2

        fix_pri = client.get(f"/api/repositories/{repo_id}/fix-priority")
        assert fix_pri.status_code == 200
        assert len(fix_pri.json()["items"]) >= 1

        contracts = client.get(f"/api/repositories/{repo_id}/contract-consistency")
        assert contracts.status_code == 200

        ev = client.get(f"/api/repositories/{repo_id}/evaluation")
        assert ev.status_code == 200

        md_report = client.get(f"/api/repositories/{repo_id}/report")
        assert md_report.status_code == 200
        assert "demo-app" in md_report.text.lower()

        json_report = client.get(f"/api/repositories/{repo_id}/report?format=json")
        assert json_report.status_code == 200
        assert "risk_fingerprint" in json_report.json()

        # 3. Re-submit unchanged HEAD -> same commit detected without new snapshot
        same = client.post("/api/repositories/analyze", json={"url": fake_url})
        assert same.status_code == 200
        assert same.json()["analysis_outcome"] == "unchanged_head"
        assert same.json()["outcome_message"] == "No new commits since your last analysis"

        # 4. Commit a new module & re-analyze -> snapshot 2 + comparison
        (repo_dir / "app" / "heavy.py").write_text(
            "def complex_flow(a, b, c):\n    if a and b:\n        for i in range(10):\n            if i % 2 == 0 and c:\n                return i\n    elif b:\n        return -1\n    return 0\n",
            encoding="utf-8",
        )
        _git(repo_dir, "add", "app/heavy.py")
        _git(repo_dir, "commit", "-m", "feat: add heavy module")

        second = client.post("/api/repositories/analyze", json={"url": fake_url})
        assert second.status_code == 200

        hist = client.get(f"/api/repositories/{repo_id}/history")
        assert hist.status_code == 200
        assert hist.json()["snapshot_count"] == 2

        comp = client.get(f"/api/repositories/{repo_id}/compare")
        assert comp.status_code == 200
        comp_body = comp.json()
        assert comp_body["has_comparison"] is True
        assert comp_body["verdict"] in ("Risk increased", "Risk decreased", "No meaningful change")
        assert len(comp_body["dimensions"]) == 7
        assert comp_body["git_changes"]["commit_count"] == 1
        assert "alice@example.org" not in comp.text
        assert "bob@private.dev" not in comp.text

        # 5. Delete repository cleans up DB rows and cloned folder on disk
        assert repo_dir.exists()
        deleted = client.delete(f"/api/repositories/{repo_id}")
        assert deleted.status_code == 200
        assert not repo_dir.exists()
        assert client.get(f"/api/repositories/{repo_id}").status_code == 404
