import logging
import subprocess
from pathlib import Path
from typing import Optional
from sqlalchemy.orm import Session

from app.models.repository import Repository
from app.models.snapshot import AnalysisSnapshot
from app.schemas.comparison import (
    ComparisonResponse,
    ContractFindingChanges,
    ContractFindingSummary,
    DimensionDeltaItem,
    FileDeltaItem,
    FixPriorityChanges,
    FixPriorityDeltaItem,
    GitCommitItem,
    GitRangeSummary,
    SignalGroupVerdict,
    SnapshotSummary,
)

logger = logging.getLogger(__name__)

VERDICT_THRESHOLD = 2.0
MAX_SNAPSHOTS_PER_REPO = 20

DIMENSION_ORDER = [
    ("structural", "Structural Risk", "code_state"),
    ("defect", "Defect Risk", "history_and_people"),
    ("technical_debt", "Technical Debt Risk", "code_state"),
    ("test", "Test Risk", "code_state"),
    ("change_volatility", "Change Volatility", "history_and_people"),
    ("dependency", "Dependency Risk", "code_state"),
    ("socio_technical", "Socio-Technical Risk", "history_and_people"),
]

DIMENSION_WEIGHTS = {
    "structural": 0.18,
    "defect": 0.20,
    "technical_debt": 0.14,
    "test": 0.20,
    "change_volatility": 0.12,
    "dependency": 0.08,
    "socio_technical": 0.08,
}

CODE_STATE_DIMENSIONS = {"structural", "technical_debt", "test", "dependency"}
HISTORY_PEOPLE_DIMENSIONS = {"defect", "change_volatility", "socio_technical"}

HISTORY_EXPLANATION_NOTE = (
    "Bug-fix commits increase historical defect and churn counters, which can temporarily "
    "raise history-based dimensions even when the underlying code got healthier."
)


def to_snapshot_summary(snap: AnalysisSnapshot) -> SnapshotSummary:
    return SnapshotSummary(
        id=snap.id,
        repo_id=snap.repo_id,
        commit_sha=snap.commit_sha,
        short_sha=snap.commit_sha[:7],
        created_at=snap.created_at,
        overall_score=snap.overall_score,
        overall_level=snap.overall_level,
        ownership_concentration=snap.ownership_concentration,
        totals=snap.totals or {},
    )


def save_snapshot_and_prune(
    db: Session,
    repo_id: int,
    commit_sha: str,
    fingerprint: dict,
    file_signals: list[dict],
    fix_priorities: list[dict],
    contract_data: dict,
    ownership_data: dict,
    lang_data: dict,
    git_data: dict,
) -> AnalysisSnapshot:
    """Persists an immutable snapshot and keeps at most MAX_SNAPSHOTS_PER_REPO per repository."""
    dims_raw = fingerprint.get("dimensions", {})
    dim_scores = {}
    for key, label, _ in DIMENSION_ORDER:
        dim_entry = dims_raw.get(key, {})
        dim_scores[key] = {
            "name": dim_entry.get("name", label),
            "score": float(dim_entry.get("score", 0.0)),
            "level": dim_entry.get("level", "LOW"),
        }

    fix_snapshot = [
        {
            "rank": item.get("rank"),
            "target_path": item.get("target_path"),
            "priority": item.get("priority"),
            "risk_score": float(item.get("risk_score", 0.0)),
            "remediation_effort": item.get("remediation_effort", "MEDIUM"),
            "recommended_investigation": item.get("recommended_investigation", ""),
        }
        for item in fix_priorities
    ]

    contracts_snapshot = [
        {
            "finding_type": f.get("finding_type", ""),
            "severity": f.get("severity", "MEDIUM"),
            "artifact_a": f.get("artifact_a", ""),
            "artifact_b": f.get("artifact_b", ""),
            "message": f.get("conflict", ""),
        }
        for f in contract_data.get("findings", [])
    ]

    totals = {
        "files": int(lang_data.get("total_files", 0)),
        "source_files": int(lang_data.get("source_files_count", 0)),
        "loc": int(lang_data.get("total_loc", 0)),
        "source_loc": int(lang_data.get("source_loc", 0)),
        "commits": int(git_data.get("total_commits", 0)),
        "contributors": int(len(ownership_data.get("contributors_summary", []))),
    }

    snap = AnalysisSnapshot(
        repo_id=repo_id,
        commit_sha=commit_sha,
        overall_score=float(fingerprint.get("overall_score", 0.0)),
        overall_level=fingerprint.get("overall_level", "LOW"),
        dimension_scores=dim_scores,
        file_signals=file_signals,
        fix_priorities=fix_snapshot,
        contract_findings=contracts_snapshot,
        ownership_concentration=float(ownership_data.get("overall_concentration_score", 0.0)),
        totals=totals,
    )
    db.add(snap)
    db.flush()

    # Keep only the latest MAX_SNAPSHOTS_PER_REPO snapshots for this repository
    existing_ids = [
        row[0]
        for row in db.query(AnalysisSnapshot.id)
        .filter(AnalysisSnapshot.repo_id == repo_id)
        .order_by(AnalysisSnapshot.created_at.desc(), AnalysisSnapshot.id.desc())
        .all()
    ]
    if len(existing_ids) > MAX_SNAPSHOTS_PER_REPO:
        ids_to_delete = existing_ids[MAX_SNAPSHOTS_PER_REPO:]
        db.query(AnalysisSnapshot).filter(AnalysisSnapshot.id.in_(ids_to_delete)).delete(
            synchronize_session=False
        )

    return snap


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
        if delta >= threshold:
            return "Risk increased"
        if delta <= -threshold:
            return "Risk decreased"
        return "No meaningful change"

    @classmethod
    def _build_git_range(
        cls,
        repo_path: Optional[str],
        from_sha: str,
        to_sha: str,
    ) -> GitRangeSummary:
        if from_sha == to_sha:
            return GitRangeSummary(
                git_available=True,
                from_sha=from_sha,
                to_sha=to_sha,
                commit_count=0,
                authors_count=0,
                author_names=[],
                files_changed_count=0,
                commits=[],
                note="Both snapshots point to the same commit SHA.",
            )

        if not repo_path or not Path(repo_path).exists() or not (Path(repo_path) / ".git").exists():
            return GitRangeSummary(
                git_available=False,
                from_sha=from_sha,
                to_sha=to_sha,
                commit_count=0,
                authors_count=0,
                author_names=[],
                files_changed_count=0,
                commits=[],
                note="Local git clone is unavailable; showing snapshot-only comparison.",
            )

        def run_git(args: list[str]) -> subprocess.CompletedProcess[str]:
            return subprocess.run(
                ["git", "-C", repo_path, *args],
                capture_output=True,
                text=True,
                timeout=15,
                check=False,
            )

        # Verify both commits exist locally and from_sha is an ancestor of to_sha
        c_from = run_git(["cat-file", "-e", f"{from_sha}^{{commit}}"])
        c_to = run_git(["cat-file", "-e", f"{to_sha}^{{commit}}"])
        if c_from.returncode != 0 or c_to.returncode != 0:
            return GitRangeSummary(
                git_available=False,
                from_sha=from_sha,
                to_sha=to_sha,
                commit_count=0,
                authors_count=0,
                author_names=[],
                files_changed_count=0,
                commits=[],
                note="Previous commit could not be reached in local git history (force-push or outside fetch depth); showing snapshot-only comparison.",
            )

        ancestor_check = run_git(["merge-base", "--is-ancestor", from_sha, to_sha])
        if ancestor_check.returncode != 0:
            return GitRangeSummary(
                git_available=False,
                from_sha=from_sha,
                to_sha=to_sha,
                commit_count=0,
                authors_count=0,
                author_names=[],
                files_changed_count=0,
                commits=[],
                note="Commit history diverged (force-push or rebase detected); showing snapshot-only comparison.",
            )

        # Names only (%an), never emails
        log_proc = run_git(["log", "--format=%h%x1f%an%x1f%cI%x1f%s", f"{from_sha}..{to_sha}"])
        if log_proc.returncode != 0:
            return GitRangeSummary(
                git_available=False,
                from_sha=from_sha,
                to_sha=to_sha,
                commit_count=0,
                authors_count=0,
                author_names=[],
                files_changed_count=0,
                commits=[],
                note="Unable to read commit range from local git repository; showing snapshot-only comparison.",
            )

        commits: list[GitCommitItem] = []
        author_names_set: set[str] = set()
        lines = [ln for ln in log_proc.stdout.splitlines() if ln.strip()]
        for ln in lines:
            parts = ln.split("\x1f", 3)
            if len(parts) < 4:
                continue
            short_sha, author_name, committed_at, subject = parts
            clean_name = author_name.strip() or "Contributor"
            if "@" in clean_name:
                clean_name = "Contributor"
            author_names_set.add(clean_name)
            if len(commits) < 10:
                commits.append(
                    GitCommitItem(
                        short_sha=short_sha.strip(),
                        subject=subject.strip(),
                        author_name=clean_name,
                        committed_at=committed_at.strip(),
                    )
                )

        diff_proc = run_git(["diff", "--name-only", f"{from_sha}..{to_sha}"])
        files_changed = (
            len([f for f in diff_proc.stdout.splitlines() if f.strip()])
            if diff_proc.returncode == 0
            else 0
        )

        return GitRangeSummary(
            git_available=True,
            from_sha=from_sha,
            to_sha=to_sha,
            commit_count=len(lines),
            authors_count=len(author_names_set),
            author_names=sorted(author_names_set),
            files_changed_count=files_changed,
            commits=commits,
        )

    @classmethod
    def _compare_files(cls, from_files: list[dict], to_files: list[dict]) -> tuple[list[FileDeltaItem], list[FileDeltaItem]]:
        from_map = {f["path"]: f for f in from_files if "path" in f}
        to_map = {f["path"]: f for f in to_files if "path" in f}
        all_paths = set(from_map.keys()) | set(to_map.keys())

        risen: list[FileDeltaItem] = []
        fell: list[FileDeltaItem] = []

        for path in all_paths:
            fb = from_map.get(path)
            fa = to_map.get(path)

            if fb and fa:
                status = "modified"
            elif fa and not fb:
                status = "added"
            else:
                status = "removed"

            risk_b = float((fb or {}).get("fix_priority_score", (fb or {}).get("intrinsic_risk", 0.0)))
            risk_a = float((fa or {}).get("fix_priority_score", (fa or {}).get("intrinsic_risk", 0.0)))
            delta = round(risk_a - risk_b, 1)
            if delta == 0.0:
                continue

            comp_b = int((fb or {}).get("complexity", 0))
            comp_a = int((fa or {}).get("complexity", 0))
            comm_b = int((fb or {}).get("commit_count", 0))
            comm_a = int((fa or {}).get("commit_count", 0))
            bug_b = int((fb or {}).get("bug_fix_count", 0))
            bug_a = int((fa or {}).get("bug_fix_count", 0))
            test_b = bool((fb or {}).get("has_test", False))
            test_a = bool((fa or {}).get("has_test", False))
            own_b = float((fb or {}).get("top_owner_share", 0.0))
            own_a = float((fa or {}).get("top_owner_share", 0.0))

            changes: list[str] = []
            if status == "added":
                changes.append("new file added")
            elif status == "removed":
                changes.append("file removed")

            comp_diff = comp_a - comp_b
            if comp_diff != 0:
                changes.append(f"complexity {comp_diff:+d}")
            bug_diff = bug_a - bug_b
            if bug_diff > 0:
                noun = "commit" if bug_diff == 1 else "commits"
                changes.append(f"{bug_diff} new bug-fix {noun}")
            elif bug_diff < 0:
                changes.append(f"bug-fix count {bug_diff:+d}")
            comm_diff = comm_a - comm_b
            if comm_diff > 0 and comm_diff != bug_diff:
                changes.append(f"{comm_diff:+d} commits")
            if not test_b and test_a:
                changes.append("test file now exists")
            elif test_b and not test_a:
                changes.append("test coverage lost")
            own_diff = round(own_a - own_b, 1)
            if abs(own_diff) >= 1.0:
                changes.append(f"top owner share {own_diff:+.1f}%")

            if not changes:
                changes.append(f"composite score {delta:+.1f}")

            item = FileDeltaItem(
                path=path,
                risk_before=round(risk_b, 1),
                risk_after=round(risk_a, 1),
                risk_delta=delta,
                complexity_before=comp_b,
                complexity_after=comp_a,
                commits_before=comm_b,
                commits_after=comm_a,
                bug_fixes_before=bug_b,
                bug_fixes_after=bug_a,
                has_test_before=test_b,
                has_test_after=test_a,
                top_owner_share_before=round(own_b, 1),
                top_owner_share_after=round(own_a, 1),
                signal_changes=changes,
                status=status,
            )

            if delta > 0:
                risen.append(item)
            else:
                fell.append(item)

        risen.sort(key=lambda x: x.risk_delta, reverse=True)
        fell.sort(key=lambda x: x.risk_delta)
        return risen[:5], fell[:5]

    @classmethod
    def _compare_fix_priorities(cls, from_items: list[dict], to_items: list[dict]) -> FixPriorityChanges:
        from_map = {it["target_path"]: it for it in from_items if "target_path" in it}
        to_map = {it["target_path"]: it for it in to_items if "target_path" in it}

        resolved: list[FixPriorityDeltaItem] = []
        new_items: list[FixPriorityDeltaItem] = []
        still_open: list[FixPriorityDeltaItem] = []

        for path, fb in from_map.items():
            rb = float(fb.get("risk_score", 0.0))
            if path not in to_map:
                resolved.append(
                    FixPriorityDeltaItem(
                        target_path=path,
                        priority_before=fb.get("priority"),
                        priority_after=None,
                        risk_before=rb,
                        risk_after=None,
                        risk_delta=round(-rb, 1),
                        change_type="resolved",
                    )
                )
            else:
                fa = to_map[path]
                ra = float(fa.get("risk_score", 0.0))
                diff = round(ra - rb, 1)
                if diff <= -10.0:
                    resolved.append(
                        FixPriorityDeltaItem(
                            target_path=path,
                            priority_before=fb.get("priority"),
                            priority_after=fa.get("priority"),
                            risk_before=rb,
                            risk_after=ra,
                            risk_delta=diff,
                            change_type="resolved",
                        )
                    )
                else:
                    still_open.append(
                        FixPriorityDeltaItem(
                            target_path=path,
                            priority_before=fb.get("priority"),
                            priority_after=fa.get("priority"),
                            risk_before=rb,
                            risk_after=ra,
                            risk_delta=diff,
                            change_type="still_open",
                        )
                    )

        for path, fa in to_map.items():
            if path not in from_map:
                ra = float(fa.get("risk_score", 0.0))
                new_items.append(
                    FixPriorityDeltaItem(
                        target_path=path,
                        priority_before=None,
                        priority_after=fa.get("priority"),
                        risk_before=None,
                        risk_after=ra,
                        risk_delta=ra,
                        change_type="new",
                    )
                )

        resolved.sort(key=lambda x: x.risk_delta or 0.0)
        new_items.sort(key=lambda x: x.risk_after or 0.0, reverse=True)
        still_open.sort(key=lambda x: x.risk_after or 0.0, reverse=True)

        return FixPriorityChanges(resolved=resolved, new=new_items, still_open=still_open)

    @classmethod
    def _compare_contracts(cls, from_contracts: list[dict], to_contracts: list[dict]) -> ContractFindingChanges:
        def sig(c: dict) -> tuple[str, str, str, str]:
            return (
                str(c.get("finding_type", "")),
                str(c.get("artifact_a", "")),
                str(c.get("artifact_b", "")),
                str(c.get("message", "")),
            )

        from_map = {sig(c): c for c in from_contracts}
        to_map = {sig(c): c for c in to_contracts}

        resolved = [
            ContractFindingSummary(
                finding_type=c.get("finding_type", ""),
                severity=c.get("severity", "MEDIUM"),
                artifact_a=c.get("artifact_a", ""),
                artifact_b=c.get("artifact_b", ""),
                message=c.get("message", ""),
            )
            for k, c in from_map.items()
            if k not in to_map
        ]
        newly_introduced = [
            ContractFindingSummary(
                finding_type=c.get("finding_type", ""),
                severity=c.get("severity", "MEDIUM"),
                artifact_a=c.get("artifact_a", ""),
                artifact_b=c.get("artifact_b", ""),
                message=c.get("message", ""),
            )
            for k, c in to_map.items()
            if k not in from_map
        ]

        return ContractFindingChanges(resolved=resolved, newly_introduced=newly_introduced)

    @classmethod
    def _build_template_summary(
        cls,
        verdict: str,
        before: float,
        after: float,
        overall_delta: float,
        dimensions: list[DimensionDeltaItem],
        top_risen: list[FileDeltaItem],
        top_fell: list[FileDeltaItem],
        fix_changes: FixPriorityChanges,
    ) -> str:
        abs_delta = abs(overall_delta)
        if verdict == "Risk decreased":
            lead = f"Risk decreased by {abs_delta:.1f} points ({before:.1f} to {after:.1f})."
            best_dim = min(dimensions, key=lambda d: d.delta)
            if best_dim.delta < 0:
                detail = f" Biggest improvement: {best_dim.name} ({best_dim.delta:+.1f})"
                if best_dim.key == "test":
                    newly_tested = sum(1 for f in top_fell if not f.has_test_before and f.has_test_after)
                    if newly_tested > 0:
                        detail += f" because tests were added for {newly_tested} file(s)"
                elif fix_changes.resolved:
                    detail += f" with {len(fix_changes.resolved)} fix-priority item(s) resolved"
                detail += "."
            else:
                detail = ""
            return lead + detail

        if verdict == "Risk increased":
            lead = f"Risk increased by {abs_delta:.1f} points ({before:.1f} to {after:.1f})."
            worst_dim = max(dimensions, key=lambda d: d.delta)
            if worst_dim.delta > 0:
                detail = f" Biggest driver: {worst_dim.name} ({worst_dim.delta:+.1f})"
                if top_risen:
                    detail += f" led by {top_risen[0].path}"
                detail += "."
            else:
                detail = ""
            return lead + detail

        return (
            f"No meaningful change ({overall_delta:+.1f} points, {before:.1f} to {after:.1f}; "
            f"verdict threshold is +/-{VERDICT_THRESHOLD:.1f} points)."
        )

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
        code_weighted = 0.0
        history_weighted = 0.0

        for key, label, group in DIMENSION_ORDER:
            before_val = round(float(from_dims.get(key, {}).get("score", 0.0)), 1)
            after_val = round(float(to_dims.get(key, {}).get("score", 0.0)), 1)
            delta = round(after_val - before_val, 1)
            weight = DIMENSION_WEIGHTS[key]
            contrib = round(delta * weight, 2)

            if group == "code_state":
                code_weighted += delta * weight
            else:
                history_weighted += delta * weight

            dimensions.append(
                DimensionDeltaItem(
                    key=key,
                    name=label,
                    signal_group=group,
                    before=before_val,
                    after=after_val,
                    delta=delta,
                    weight=weight,
                    weighted_contribution=contrib,
                )
            )

        overall_before = round(float(from_snap.overall_score), 1)
        overall_after = round(float(to_snap.overall_score), 1)
        overall_delta = round(overall_after - overall_before, 1)
        contributions_sum = round(sum(d.weighted_contribution for d in dimensions), 2)
        verdict = cls._verdict(overall_delta)

        code_delta_rounded = round(code_weighted, 2)
        history_delta_rounded = round(history_weighted, 2)

        code_state_verdict = SignalGroupVerdict(
            group_key="code_state",
            label="Code-state signals",
            verdict=cls._group_verdict(code_delta_rounded),
            weighted_delta=code_delta_rounded,
            dimensions=[d.name for d in dimensions if d.signal_group == "code_state"],
            note="Reflects current AST complexity, technical debt, automated test coverage, and dependencies.",
        )

        history_people_verdict = SignalGroupVerdict(
            group_key="history_and_people",
            label="History and people signals",
            verdict=cls._group_verdict(history_delta_rounded),
            weighted_delta=history_delta_rounded,
            dimensions=[d.name for d in dimensions if d.signal_group == "history_and_people"],
            note=HISTORY_EXPLANATION_NOTE,
        )

        top_risen, top_fell = cls._compare_files(
            from_snap.file_signals or [],
            to_snap.file_signals or [],
        )
        fix_changes = cls._compare_fix_priorities(
            from_snap.fix_priorities or [],
            to_snap.fix_priorities or [],
        )
        contract_changes = cls._compare_contracts(
            from_snap.contract_findings or [],
            to_snap.contract_findings or [],
        )
        git_changes = cls._build_git_range(
            repo.local_path,
            from_snap.commit_sha,
            to_snap.commit_sha,
        )
        summary = cls._build_template_summary(
            verdict,
            overall_before,
            overall_after,
            overall_delta,
            dimensions,
            top_risen,
            top_fell,
            fix_changes,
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
