from typing import Optional
from fastapi import HTTPException

from app.models.repository import Repository
from app.models.snapshot import AnalysisSnapshot
from app.schemas.comparison import ComparisonResponse
from app.services.comparison import to_snapshot_summary


def resolve_comparison_pair(
    repo: Repository,
    snapshots: list[AnalysisSnapshot],
    from_snapshot_id: Optional[int],
    to_snapshot_id: Optional[int],
) -> tuple[Optional[AnalysisSnapshot], Optional[AnalysisSnapshot], Optional[ComparisonResponse]]:
    if len(snapshots) < 2 and from_snapshot_id is None and to_snapshot_id is None:
        latest = to_snapshot_summary(snapshots[0]) if snapshots else None
        msg = (
            "Baseline saved. Analyse again after your changes to see the difference."
            if len(snapshots) == 1
            else "No completed analysis snapshots exist yet for this repository."
        )
        return None, None, ComparisonResponse(
            repository_id=repo.id,
            has_comparison=False,
            verdict_threshold=2.0,
            verdict="Insufficient history",
            summary=msg,
            to_snapshot=latest,
        )

    by_id = {s.id: (idx, s) for idx, s in enumerate(snapshots)}
    if to_snapshot_id is None:
        to_idx, to_snap = 0, snapshots[0]
    else:
        pair = by_id.get(to_snapshot_id)
        if not pair:
            raise HTTPException(status_code=404, detail=f"Target snapshot {to_snapshot_id} not found for this repository.")
        to_idx, to_snap = pair

    if from_snapshot_id is not None:
        from_pair = by_id.get(from_snapshot_id)
        if not from_pair:
            raise HTTPException(status_code=404, detail=f"Baseline snapshot {from_snapshot_id} not found for this repository.")
        return from_pair[1], to_snap, None

    if to_idx + 1 >= len(snapshots):
        return None, None, ComparisonResponse(
            repository_id=repo.id,
            has_comparison=False,
            verdict_threshold=2.0,
            verdict="Insufficient history",
            summary="Baseline saved. Analyse again after your changes to see the difference.",
            to_snapshot=to_snapshot_summary(to_snap),
        )
    return snapshots[to_idx + 1], to_snap, None
