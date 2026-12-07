from app.models.repository import Repository
from app.models.snapshot import AnalysisSnapshot
from app.schemas.comparison import (
    ComparisonResponse,
    DimensionDeltaItem,
    SignalGroupVerdict,
)
from app.services.comparison_file_diff import compare_file_signals
from app.services.comparison_finding_diff import compare_fix_priorities
from app.services.comparison_git_helpers import build_git_range
from app.services.comparison_summary_helpers import build_template_summary, compare_contracts
from app.services.snapshot_store import (
    DIMENSION_ORDER,
    DIMENSION_WEIGHTS,
    HISTORY_EXPLANATION_NOTE,
    MAX_SNAPSHOTS_PER_REPO,
    VERDICT_THRESHOLD,
    save_snapshot_and_prune,
    to_snapshot_summary,
)

__all__ = [
    "ComparisonService",
    "save_snapshot_and_prune",
    "to_snapshot_summary",
    "VERDICT_THRESHOLD",
    "MAX_SNAPSHOTS_PER_REPO",
    "DIMENSION_ORDER",
    "DIMENSION_WEIGHTS",
    "HISTORY_EXPLANATION_NOTE",
]


class ComparisonService:
    """Computes evidence-backed comparisons between two analysis snapshots."""

    @staticmethod
    def _verdict(delta: float, threshold: float = VERDICT_THRESHOLD) -> str:
        if delta >= threshold:
            return "Risk increased"
        if delta <= -threshold:
            return "Risk decreased"
        return "No meaningful change"

    @staticmethod
    def _group_verdict(delta: float, threshold: float = 1.0) -> str:
        return ComparisonService._verdict(delta, threshold)

    @classmethod
    def _build_git_range(cls, repo_path, from_sha: str, to_sha: str):
        return build_git_range(repo_path, from_sha, to_sha)

    @classmethod
    def _compare_files(cls, from_files: list[dict], to_files: list[dict]):
        return compare_file_signals(from_files, to_files)

    @classmethod
    def _compare_fix_priorities(cls, from_items: list[dict], to_items: list[dict]):
        return compare_fix_priorities(from_items, to_items)

    @classmethod
    def _compare_contracts(cls, from_contracts: list[dict], to_contracts: list[dict]):
        return compare_contracts(from_contracts, to_contracts)

    @classmethod
    def compare_snapshots(
        cls,
        repo: Repository,
        from_snap: AnalysisSnapshot,
        to_snap: AnalysisSnapshot,
    ) -> ComparisonResponse:
        from_dims = from_snap.dimension_scores or {}
        to_dims = to_snap.dimension_scores or {}

        dimensions: list[DimensionDeltaItem] = []
        group_totals = {"code_state": 0.0, "history_and_people": 0.0}

        for key, label, group in DIMENSION_ORDER:
            before_val = round(float(from_dims.get(key, {}).get("score", 0.0)), 1)
            after_val = round(float(to_dims.get(key, {}).get("score", 0.0)), 1)
            delta = round(after_val - before_val, 1)
            weight = DIMENSION_WEIGHTS[key]
            contrib = round(delta * weight, 2)
            group_totals[group] += delta * weight
            dimensions.append(DimensionDeltaItem(
                key=key, name=label, signal_group=group, before=before_val,
                after=after_val, delta=delta, weight=weight, weighted_contribution=contrib,
            ))

        overall_before = round(float(from_snap.overall_score), 1)
        overall_after = round(float(to_snap.overall_score), 1)
        overall_delta = round(overall_after - overall_before, 1)
        contributions_sum = round(sum(d.weighted_contribution for d in dimensions), 2)
        verdict = cls._verdict(overall_delta)

        code_delta_rounded = round(group_totals["code_state"], 2)
        history_delta_rounded = round(group_totals["history_and_people"], 2)

        code_state_verdict = SignalGroupVerdict(
            group_key="code_state", label="Code-state signals", verdict=cls._group_verdict(code_delta_rounded),
            weighted_delta=code_delta_rounded,
            dimensions=[d.name for d in dimensions if d.signal_group == "code_state"],
            note="Reflects current AST complexity, technical debt, automated test coverage, and dependencies.",
        )
        history_people_verdict = SignalGroupVerdict(
            group_key="history_and_people", label="History and people signals", verdict=cls._group_verdict(history_delta_rounded),
            weighted_delta=history_delta_rounded,
            dimensions=[d.name for d in dimensions if d.signal_group == "history_and_people"],
            note=HISTORY_EXPLANATION_NOTE,
        )

        top_risen, top_fell = compare_file_signals(from_snap.file_signals or [], to_snap.file_signals or [])
        fix_changes = compare_fix_priorities(from_snap.fix_priorities or [], to_snap.fix_priorities or [])
        contract_changes = compare_contracts(from_snap.contract_findings or [], to_snap.contract_findings or [])
        git_changes = build_git_range(repo.local_path, from_snap.commit_sha, to_snap.commit_sha)
        summary = build_template_summary(
            verdict, overall_before, overall_after, overall_delta, dimensions, top_risen, top_fell, fix_changes
        )

        return ComparisonResponse(
            repository_id=repo.id,
            has_comparison=True,
            verdict_threshold=VERDICT_THRESHOLD,
            verdict=verdict,
            overall_before=overall_before,
            overall_after=overall_after,
            overall_delta=overall_delta,
            contributions_sum=contributions_sum,
            summary=summary,
            from_snapshot=to_snapshot_summary(from_snap),
            to_snapshot=to_snapshot_summary(to_snap),
            dimensions=dimensions,
            code_state_verdict=code_state_verdict,
            history_people_verdict=history_people_verdict,
            top_files_risen=top_risen,
            top_files_fell=top_fell,
            fix_priority_changes=fix_changes,
            contract_changes=contract_changes,
            git_changes=git_changes,
        )
