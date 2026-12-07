from unittest.mock import patch

from app.models.repository import Repository
from app.repository_mining.cloner import AnalysisTimeoutError, RepositoryCloner
from app.services.pipeline import AnalysisPipeline


def test_pipeline_marks_timeout_and_releases_active_lock(test_db):
    with test_db() as db:
        repo = Repository(url="https://github.com/acme/slow", name="slow", owner="acme", status="pending")
        db.add(repo)
        db.commit()
        db.refresh(repo)
        rid = repo.id

        with patch.object(
            RepositoryCloner,
            "acquire_repository",
            side_effect=AnalysisTimeoutError("Repository analysis exceeded the configured time limit."),
        ):
            AnalysisPipeline.execute(rid, db=db)

        db.refresh(repo)
        assert repo.status == "failed"
        assert "time limit" in (repo.error_message or "")
        assert AnalysisPipeline.is_running(rid) is False
