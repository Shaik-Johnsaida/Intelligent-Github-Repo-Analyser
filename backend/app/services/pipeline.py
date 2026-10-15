import traceback
from datetime import datetime
from pathlib import Path
from sqlalchemy.orm import Session

from app.models.repository import Repository
from app.models.commit import CommitRecord
from app.models.contributor import ContributorRecord
from app.models.findings import (
    RiskFingerprintRecord,
    RiskTimelineRecord,
    PropagationGraphRecord,
    FixPriorityRecord,
    ContractFindingRecord,
    ChangeImpactRecord
)
from app.repository_mining.cloner import RepositoryCloner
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

class AnalysisPipeline:
    """Master orchestrator executing the 7 core repository intelligence features."""

    @classmethod
    def execute(cls, repo_id: int, db: Session):
        repo = db.query(Repository).filter(Repository.id == repo_id).first()
        if not repo:
            return

        def update_progress(stage: str, percent: float):
            repo.progress_stage = stage
            repo.progress_percent = percent
            db.commit()

        try:
            repo.status = "analyzing"
            update_progress("Acquiring repository", 10.0)
            local_path, owner, name, branch = RepositoryCloner.acquire_repository(
                repo.url, progress_callback=update_progress
            )
            repo.local_path = local_path
            repo.owner = owner
            repo.name = name
            repo.default_branch = branch
            db.commit()

            # 1. Static scanning & language detection
            update_progress("Scanning source files and languages", 25.0)
            lang_data = LanguageDetector.analyze(local_path)
            files_list = lang_data.get("files", [])

            # 2. AST and structural analysis
            update_progress("Performing AST structural complexity analysis", 40.0)
            ast_data = {}
            for f in files_list:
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
            git_data = git_miner.mine(progress_callback=update_progress)

            # 5. Ownership analysis
            update_progress("Evaluating contributor ownership and concentration", 75.0)
            ownership_data = OwnershipRiskEngine.analyze_ownership(
                git_data.get("author_file_mods", {}),
                git_data.get("author_stats", {}),
                git_data.get("file_churn", {}),
                ast_data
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
            ablation_data = AblationStudyEngine.run_ablation(
                files_list, ast_data, git_data.get("file_churn", {}), ownership_data, dep_data, test_data
            )

            # 10. Persistence
            update_progress("Persisting repository intelligence records", 98.0)
            cls._persist_results(
                db, repo, lang_data, git_data, dep_data, test_data,
                ownership_data, graph_data, contract_data, fingerprint,
                timeline_data, fix_priorities, ast_data, ablation_data
            )

            repo.status = "completed"
            repo.progress_stage = "Completed"
            repo.progress_percent = 100.0
            repo.analyzed_at = datetime.utcnow()
            db.commit()

        except Exception as e:
            traceback.print_exc()
            repo.status = "failed"
            repo.progress_stage = "Failed"
            repo.error_message = str(e)
            db.commit()

    @classmethod
    def _persist_results(cls, db, repo, lang_data, git_data, dep_data, test_data, ownership_data, graph_data, contract_data, fingerprint, timeline_data, fix_priorities, ast_data, ablation_data):
        # Stats summary
        repo.stats = {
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
            "ownership": ownership_data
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
            summary=fingerprint["summary"]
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
                recorded_at=pt["recorded_at"]
            ))

        # Propagation Graph
        db.add(PropagationGraphRecord(
            repo_id=repo.id,
            nodes=graph_data.get("nodes", []),
            edges=graph_data.get("edges", []),
            blast_radius_summary=graph_data.get("blast_radius_summary", [])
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
                "confidence": item.get("confidence")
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
                recommended_investigation=item["recommended_investigation"]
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
                severity=finding.get("severity", "MEDIUM")
            ))

        # Contributors
        for c in ownership_data.get("contributors_summary", []):
            db.add(ContributorRecord(
                repo_id=repo.id,
                name=c["name"],
                email=c["email"],
                commit_count=c["commit_count"],
                lines_added=c["lines_added"],
                lines_deleted=c["lines_deleted"],
                ownership_percentage=c["commit_percentage"],
                evidence={"commits": c["commit_count"]}
            ))

        # Precompute Change Impact for top 5 critical components
        for item in fix_priorities[:5]:
            pred = ChangeImpactEngine.predict_impact(
                item["target_path"],
                git_data.get("file_churn", {}),
                git_data.get("co_change_counts", {}),
                ast_data,
                test_data,
                git_data.get("has_sufficient_history", False)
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
                explanation=pred["explanation"]
            ))

        db.commit()
