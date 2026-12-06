import logging
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
from sqlalchemy.orm import Session

from app.config import settings
from app.database import SessionLocal
from app.models.repository import Repository
from app.models.contributor import ContributorRecord
from app.models.findings import (
    RiskFingerprintRecord,
    RiskTimelineRecord,
    PropagationGraphRecord,
    FixPriorityRecord,
    ContractFindingRecord,
    ChangeImpactRecord,
)
from app.repository_mining.cloner import (
    RepositoryCloner,
    SafeAnalysisError,
    check_deadline,
)
from app.repository_mining.git_miner import GitHistoryMiner
from app.static_analysis.language_detector import LanguageDetector
from app.static_analysis.ast_analyzer import ASTAnalyzer
from app.static_analysis.dependency_extractor import DependencyExtractor
from app.static_analysis.test_analyzer import TestAnalyzer
from app.contract_analysis.consistency_checker import ContractConsistencyChecker
from app.intelligence.risk_fingerprint import RiskFingerprintEngine
from app.intelligence.risk_evolution import RiskEvolutionEngine
from app.intelligence.ownership_risk import OwnershipRiskEngine
from app.intelligence.risk_propagation import RiskPropagationGraphEngine
from app.intelligence.fix_priority import FixPriorityEngine
from app.intelligence.change_impact import ChangeImpactEngine
from app.intelligence.ablation import AblationStudyEngine
from app.services.comparison import save_snapshot_and_prune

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

            # 1. Static scanning & language detection
            update_progress("Scanning source files and languages", 25.0)
            lang_data = LanguageDetector.analyze(local_path, deadline=deadline)
            files_list = lang_data.get("files", [])

            # 2. AST and structural analysis
            update_progress("Performing AST structural complexity analysis", 40.0)
            ast_data = {}
            for idx, f in enumerate(files_list):
                if idx % 50 == 0:
                    check_deadline(deadline)
                rel_p = f["path"]
                full_p = Path(local_path) / rel_p
                ast_info = ASTAnalyzer.analyze_file(full_p, rel_p, f["language"])
                ast_data[rel_p] = ast_info

            # 3. Dependency & Test extraction
            update_progress("Analyzing dependencies and test suites", 50.0)
            dep_data = DependencyExtractor.extract_dependencies(local_path)
            test_data = TestAnalyzer.analyze(local_path, files_list)

            # 4. Git history mining
            update_progress("Mining Git commits, churn, and defect signals", 65.0)
            git_miner = GitHistoryMiner(local_path)
            git_data = git_miner.mine(progress_callback=update_progress, deadline=deadline)

            # 5. Ownership analysis
            update_progress("Evaluating contributor ownership and concentration", 75.0)
            ownership_data = OwnershipRiskEngine.analyze_ownership(
                git_data.get("author_file_mods", {}),
                git_data.get("author_stats", {}),
                git_data.get("file_churn", {}),
                ast_data,
            )

            # 6. Propagation Graph & Blast Radius
            update_progress("Constructing risk propagation graph", 82.0)
            graph_data = RiskPropagationGraphEngine.build_graph(
                files_list, ast_data, git_data.get("co_change_counts", {}), git_data.get("file_churn", {})
            )

            # 7. Contract consistency
            update_progress("Verifying cross-artifact contract consistency", 88.0)
            contract_data = ContractConsistencyChecker.check_consistency(local_path, files_list)

            # 8. Risk Fingerprint & Timeline
            update_progress("Synthesizing multi-signal risk fingerprint and evolution", 92.0)
            fingerprint = RiskFingerprintEngine.generate_fingerprint(
                files_list, ast_data, git_data, dep_data, test_data, ownership_data
            )
            timeline_data = RiskEvolutionEngine.compute_evolution(
                git_data.get("commits", []), git_data.get("file_churn", {}), dep_data, test_data
            )

            # 9. Multi-signal fix priority
            update_progress("Calculating multi-signal remediation priorities", 96.0)
            fix_priorities = FixPriorityEngine.prioritize(
                files_list, ast_data, git_data.get("file_churn", {}), test_data, ownership_data, graph_data
            )

            # 9.5 Run reproducible ablation experiment (P1.6)
            check_deadline(deadline)
            ablation_data = AblationStudyEngine.run_ablation(
                files_list, ast_data, git_data.get("file_churn", {}), ownership_data, dep_data, test_data
            )

            # 10. Persistence
            update_progress("Persisting repository intelligence records", 98.0)
            commit_sha = RepositoryCloner.get_head_sha(local_path)
            cls._persist_results(
                session, repo, commit_sha, lang_data, git_data, dep_data, test_data,
                ownership_data, graph_data, contract_data, fingerprint,
                timeline_data, fix_priorities, ast_data, ablation_data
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
    def _build_file_signals(
        cls,
        lang_data: dict,
        ast_data: dict,
        git_data: dict,
        test_data: dict,
        ownership_data: dict,
        graph_data: dict,
        fix_priorities: list[dict],
    ) -> list[dict]:
        source_files = lang_data.get("source_files", [])
        file_churn = git_data.get("file_churn", {})
        protected_set = set(test_data.get("protected_sources", []))
        unprotected_sample = set(test_data.get("unprotected_sources_sample", []))
        critical_modules = set(ownership_data.get("critical_concentrated_modules", []))
        module_top_share = {
            m["module_path"]: float(m.get("top_contributor_share", 0.0))
            for m in ownership_data.get("modules", [])
        }
        node_map = {n["path"]: n for n in graph_data.get("nodes", [])}
        fix_map = {it["target_path"]: float(it.get("risk_score", 0.0)) for it in fix_priorities}

        signals: list[dict] = []
        for f in source_files:
            path = f["path"]
            ast_info = ast_data.get(path, {})
            churn_info = file_churn.get(path, {})
            complexity = int(ast_info.get("cyclomatic_complexity", 1))
            tech_debt = float(ast_info.get("technical_debt_score", 0.0))
            commits = int(churn_info.get("commits", 0))
            bug_fixes = int(churn_info.get("defect_fixes", 0))
            has_test = path in protected_set or (
                bool(test_data.get("has_tests")) and path not in unprotected_sample and not protected_set
            )
            mod_name = Path(path).parent.as_posix()
            if mod_name == ".":
                mod_name = "root"
            top_owner_share = module_top_share.get(mod_name, 0.0)
            node_info = node_map.get(path, {})
            intrinsic_risk = float(node_info.get("risk_score", 0.0))
            dependents = int(node_info.get("direct_dependents_count", 0))

            if path in fix_map:
                fp_score = fix_map[path]
            else:
                is_concentrated = mod_name in critical_modules
                s_defect = min(30.0, bug_fixes * 10.0)
                s_debt = min(25.0, (complexity * 1.0) + (tech_debt * 0.2))
                s_churn = min(20.0, commits * 2.0)
                s_dep = min(15.0, dependents * 3.0)
                s_gap = (6.0 if not has_test else 0.0) + (4.0 if is_concentrated else 0.0)
                fp_score = round(min(100.0, s_defect + s_debt + s_churn + s_dep + s_gap), 1)

            signals.append({
                "path": path,
                "fix_priority_score": fp_score,
                "intrinsic_risk": intrinsic_risk,
                "complexity": complexity,
                "commit_count": commits,
                "bug_fix_count": bug_fixes,
                "has_test": has_test,
                "top_owner_share": round(top_owner_share, 1),
            })

        return signals

    @classmethod
    def _persist_results(cls, db, repo, commit_sha, lang_data, git_data, dep_data, test_data, ownership_data, graph_data, contract_data, fingerprint, timeline_data, fix_priorities, ast_data, ablation_data):
        # Stats summary (contributor emails are never stored)
        repo.stats = {
            "commit_sha": commit_sha,
            "total_files": lang_data.get("total_files", 0),
            "source_files_count": lang_data.get("source_files_count", 0),
            "total_loc": lang_data.get("total_loc", 0),
            "source_loc": lang_data.get("source_loc", 0),
            "primary_language": lang_data.get("primary_language", "Unknown"),
            "language_percentages": lang_data.get("language_percentages", {}),
            "total_commits": git_data.get("total_commits", 0),
            "total_dependencies": dep_data.get("total_dependencies", 0),
            "has_tests": test_data.get("has_tests", False),
            "test_protection_ratio": test_data.get("protection_ratio", 0.0),
            "total_contributors": len(ownership_data.get("contributors_summary", [])),
            "contract_findings_count": contract_data.get("total_findings", 0),
            "contract_coverage": contract_data.get("coverage", {}),
            "ablation": ablation_data,
            "ownership": ownership_data,
        }

        # Clear previous findings if re-analyzing
        db.query(RiskFingerprintRecord).filter(RiskFingerprintRecord.repo_id == repo.id).delete()
        db.query(RiskTimelineRecord).filter(RiskTimelineRecord.repo_id == repo.id).delete()
        db.query(PropagationGraphRecord).filter(PropagationGraphRecord.repo_id == repo.id).delete()
        db.query(FixPriorityRecord).filter(FixPriorityRecord.repo_id == repo.id).delete()
        db.query(ContractFindingRecord).filter(ContractFindingRecord.repo_id == repo.id).delete()
        db.query(ContributorRecord).filter(ContributorRecord.repo_id == repo.id).delete()
        db.query(ChangeImpactRecord).filter(ChangeImpactRecord.repo_id == repo.id).delete()

        # Risk Fingerprint
        db.add(RiskFingerprintRecord(
            repo_id=repo.id,
            overall_score=fingerprint["overall_score"],
            overall_level=fingerprint["overall_level"],
            confidence=fingerprint["confidence"],
            dimensions=fingerprint["dimensions"],
            summary=fingerprint["summary"],
        ))

        # Risk Timeline
        for pt in timeline_data.get("timeline", []):
            db.add(RiskTimelineRecord(
                repo_id=repo.id,
                period=pt["period"],
                commit_hash=pt.get("commit_hash"),
                risk_score=pt["risk_score"],
                risk_delta=pt.get("risk_delta", 0.0),
                contributing_events=pt.get("contributing_events", []),
                root_cause_analysis=pt.get("root_cause_analysis", []),
                recorded_at=pt["recorded_at"],
            ))

        # Propagation Graph
        db.add(PropagationGraphRecord(
            repo_id=repo.id,
            nodes=graph_data.get("nodes", []),
            edges=graph_data.get("edges", []),
            blast_radius_summary=graph_data.get("blast_radius_summary", []),
        ))

        # Fix Priorities
        for item in fix_priorities:
            evidence_enriched = {
                **item.get("evidence", {}),
                "post_remediation_score": item.get("post_remediation_score"),
                "risk_reduction_potential": item.get("risk_reduction_potential"),
                "risk_reduction_pct": item.get("risk_reduction_pct"),
                "remediation_effort": item.get("remediation_effort"),
                "ranking_rationale": item.get("ranking_rationale"),
                "confidence": item.get("confidence"),
            }
            db.add(FixPriorityRecord(
                repo_id=repo.id,
                rank=item["rank"],
                target_path=item["target_path"],
                priority=item["priority"],
                risk_score=item["risk_score"],
                evidence=evidence_enriched,
                contributing_signals=item["contributing_signals"],
                affected_components=item["affected_components"],
                recommended_investigation=item["recommended_investigation"],
            ))

        # Contract Findings
        for finding in contract_data.get("findings", []):
            db.add(ContractFindingRecord(
                repo_id=repo.id,
                finding_type=finding["finding_type"],
                artifact_a=finding["artifact_a"],
                artifact_b=finding["artifact_b"],
                conflict=finding["conflict"],
                evidence=finding["evidence"],
                severity=finding.get("severity", "MEDIUM"),
            ))

        # Contributors (email intentionally omitted for privacy)
        for c in ownership_data.get("contributors_summary", []):
            db.add(ContributorRecord(
                repo_id=repo.id,
                name=c["name"],
                email=None,
                commit_count=c["commit_count"],
                lines_added=c["lines_added"],
                lines_deleted=c["lines_deleted"],
                ownership_percentage=c["commit_percentage"],
                evidence={"commits": c["commit_count"], "contributor_id": c.get("contributor_id")},
            ))

        # Precompute Change Impact for prioritized & source components (up to 100 files)
        precomputed_paths: list[str] = []
        seen_paths: set[str] = set()
        for item in fix_priorities:
            p = item["target_path"]
            if p not in seen_paths:
                seen_paths.add(p)
                precomputed_paths.append(p)
        for f in lang_data.get("source_files", []):
            if len(precomputed_paths) >= 100:
                break
            p = f["path"]
            if p not in seen_paths:
                seen_paths.add(p)
                precomputed_paths.append(p)

        for target_path in precomputed_paths[:100]:
            pred = ChangeImpactEngine.predict_impact(
                target_path,
                git_data.get("file_churn", {}),
                git_data.get("co_change_counts", {}),
                ast_data,
                test_data,
                git_data.get("has_sufficient_history", False),
            )
            db.add(ChangeImpactRecord(
                repo_id=repo.id,
                target_file=pred["target_file"],
                risk_score=pred["risk_score"],
                risk_level=pred["risk_level"],
                confidence=pred["confidence"],
                predicted_affected_files=pred["predicted_affected_files"],
                predicted_affected_modules=pred["predicted_affected_modules"],
                estimated_change_scope=pred["estimated_change_scope"],
                historical_evidence=pred["historical_evidence"],
                contributing_factors=pred["contributing_factors"],
                explanation=pred["explanation"],
            ))

        file_signals = cls._build_file_signals(
            lang_data, ast_data, git_data, test_data, ownership_data, graph_data, fix_priorities
        )
        save_snapshot_and_prune(
            db=db,
            repo_id=repo.id,
            commit_sha=commit_sha,
            fingerprint=fingerprint,
            file_signals=file_signals,
            fix_priorities=fix_priorities,
            contract_data=contract_data,
            ownership_data=ownership_data,
            lang_data=lang_data,
            git_data=git_data,
        )

        db.commit()
