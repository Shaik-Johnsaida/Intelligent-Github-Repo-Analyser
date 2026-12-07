import logging
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
from sqlalchemy.orm import Session

from app.config import settings
from app.contract_analysis.consistency_checker import ContractConsistencyChecker
from app.database import SessionLocal
from app.intelligence.ablation import AblationStudyEngine
from app.intelligence.fix_priority import FixPriorityEngine
from app.intelligence.ownership_risk import OwnershipRiskEngine
from app.intelligence.risk_evolution import RiskEvolutionEngine
from app.intelligence.risk_fingerprint import RiskFingerprintEngine
from app.intelligence.risk_propagation import RiskPropagationGraphEngine
from app.models.repository import Repository
from app.repository_mining.cloner import RepositoryCloner, SafeAnalysisError, check_deadline
from app.repository_mining.git_miner import GitHistoryMiner
from app.services.pipeline_persistence import build_file_signals, persist_analysis_results
from app.static_analysis.ast_analyzer import ASTAnalyzer
from app.static_analysis.dependency_extractor import DependencyExtractor
from app.static_analysis.language_detector import LanguageDetector
from app.static_analysis.test_analyzer import TestAnalyzer

logger = logging.getLogger(__name__)


class AnalysisPipeline:
    """Master orchestrator executing the 7 core repository intelligence features."""

    _runs_lock = threading.Lock()
    _active_repo_ids: set[int] = set()
    _queued_runs: dict[int, float] = {}
    _QUEUE_STALE_SECONDS = 30.0

    @classmethod
    def mark_queued(cls, repo_id: int) -> None:
        with cls._runs_lock:
            cls._queued_runs[repo_id] = time.monotonic()

    @classmethod
    def is_running(cls, repo_id: int) -> bool:
        now = time.monotonic()
        with cls._runs_lock:
            if repo_id in cls._active_repo_ids:
                return True
            queued_at = cls._queued_runs.get(repo_id)
            if queued_at is not None:
                if (now - queued_at) < cls._QUEUE_STALE_SECONDS:
                    return True
                cls._queued_runs.pop(repo_id, None)
            return False

    @staticmethod
    def _collect_ast_data(local_path: str, files_list: list[dict], deadline: float) -> dict:
        ast_data = {}
        for idx, f in enumerate(files_list):
            if idx % 50 == 0:
                check_deadline(deadline)
            rel_p = f["path"]
            ast_data[rel_p] = ASTAnalyzer.analyze_file(Path(local_path) / rel_p, rel_p, f["language"])
        return ast_data

    @classmethod
    def execute(cls, repo_id: int, db: Optional[Session] = None):
        with cls._runs_lock:
            cls._queued_runs.pop(repo_id, None)
            cls._active_repo_ids.add(repo_id)

        owns_session = db is None
        session = SessionLocal() if owns_session else db
        deadline = time.monotonic() + settings.ANALYSIS_TIMEOUT_SECONDS
        repo: Optional[Repository] = None

        try:
            repo = session.query(Repository).filter(Repository.id == repo_id).first()
            if not repo:
                return

            def update_progress(stage: str, percent: float):
                check_deadline(deadline)
                repo.progress_stage = stage
                repo.progress_percent = percent
                session.commit()

            repo.status = "analyzing"
            repo.error_message = None
            update_progress("Acquiring repository", 10.0)

            local_path, owner, name, branch = RepositoryCloner.acquire_repository(
                repo.url, progress_callback=update_progress, deadline=deadline
            )
            repo.local_path = local_path
            repo.owner = owner
            repo.name = name
            repo.default_branch = branch
            session.commit()

            update_progress("Scanning source files and languages", 25.0)
            lang_data = LanguageDetector.analyze(local_path, deadline=deadline)
            files_list = lang_data.get("files", [])

            update_progress("Performing AST structural complexity analysis", 40.0)
            ast_data = cls._collect_ast_data(local_path, files_list, deadline)

            update_progress("Analyzing dependencies and test suites", 50.0)
            dep_data = DependencyExtractor.extract_dependencies(local_path)
            test_data = TestAnalyzer.analyze(local_path, files_list)

            update_progress("Mining Git commits, churn, and defect signals", 65.0)
            git_data = GitHistoryMiner(local_path).mine(progress_callback=update_progress, deadline=deadline)

            update_progress("Evaluating contributor ownership and concentration", 75.0)
            ownership_data = OwnershipRiskEngine.analyze_ownership(
                git_data.get("author_file_mods", {}),
                git_data.get("author_stats", {}),
                git_data.get("file_churn", {}),
                ast_data,
            )

            update_progress("Constructing risk propagation graph", 82.0)
            graph_data = RiskPropagationGraphEngine.build_graph(
                files_list, ast_data, git_data.get("co_change_counts", {}), git_data.get("file_churn", {})
            )

            update_progress("Verifying cross-artifact contract consistency", 88.0)
            contract_data = ContractConsistencyChecker.check_consistency(local_path, files_list)

            update_progress("Synthesizing multi-signal risk fingerprint and evolution", 92.0)
            fingerprint = RiskFingerprintEngine.generate_fingerprint(
                files_list, ast_data, git_data, dep_data, test_data, ownership_data
            )
            timeline_data = RiskEvolutionEngine.compute_evolution(
                git_data.get("commits", []), git_data.get("file_churn", {}), dep_data, test_data
            )

            update_progress("Calculating multi-signal remediation priorities", 96.0)
            fix_priorities = FixPriorityEngine.prioritize(
                files_list, ast_data, git_data.get("file_churn", {}), test_data, ownership_data, graph_data
            )

            check_deadline(deadline)
            ablation_data = AblationStudyEngine.run_ablation(
                files_list, ast_data, git_data.get("file_churn", {}), ownership_data, dep_data, test_data
            )

            update_progress("Persisting repository intelligence records", 98.0)
            commit_sha = RepositoryCloner.get_head_sha(local_path)
            persist_analysis_results(
                session, repo, commit_sha, lang_data, git_data, dep_data, test_data,
                ownership_data, graph_data, contract_data, fingerprint,
                timeline_data, fix_priorities, ast_data, ablation_data,
            )

            repo.status = "completed"
            repo.progress_stage = "Completed"
            repo.progress_percent = 100.0
            repo.analyzed_at = datetime.now(timezone.utc)
            session.commit()
            logger.info("Analysis completed for repo_id=%s (%s/%s)", repo.id, owner, name)

        except SafeAnalysisError as exc:
            logger.warning("Analysis halted for repo_id=%s: %s", repo_id, str(exc))
            if repo is not None:
                session.rollback()
                repo.status = "failed"
                repo.progress_stage = "Failed"
                repo.error_message = str(exc)
                session.commit()
        except Exception:
            logger.exception("Analysis pipeline failed for repo_id=%s", repo_id)
            if repo is not None:
                session.rollback()
                repo.status = "failed"
                repo.progress_stage = "Failed"
                repo.error_message = "Analysis failed due to an internal processing error. Please try again later."
                session.commit()
        finally:
            with cls._runs_lock:
                cls._active_repo_ids.discard(repo_id)
                cls._queued_runs.pop(repo_id, None)
            if owns_session:
                session.close()

    @classmethod
    def _build_file_signals(cls, *args, **kwargs) -> list[dict]:
        return build_file_signals(*args, **kwargs)
