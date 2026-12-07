from sqlalchemy.orm import Session

from app.models.snapshot import AnalysisSnapshot
from app.schemas.comparison import SnapshotSummary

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
