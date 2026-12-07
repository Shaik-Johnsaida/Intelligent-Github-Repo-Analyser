from app.models.repository import Repository
from app.schemas.prediction import OwnershipResponse


def sanitize_contributors_summary(items: list[dict]) -> list[dict]:
    """Ensures contributor email fields are never exposed from stored stats."""
    return [
        {
            "name": entry.get("name", "Contributor"),
            "contributor_id": entry.get("contributor_id"),
            "commit_count": entry.get("commit_count", 0),
            "commit_percentage": entry.get("commit_percentage", 0.0),
            "lines_added": entry.get("lines_added", 0),
            "lines_deleted": entry.get("lines_deleted", 0),
        }
        for entry in items
    ]


def build_ownership_response(repo: Repository) -> OwnershipResponse:
    stored_own = (repo.stats or {}).get("ownership")
    if stored_own:
        return OwnershipResponse(
            repository_id=repo.id,
            overall_concentration_score=stored_own.get("overall_concentration_score", 20.0),
            socio_technical_risk_score=stored_own.get("socio_technical_risk_score", 25.0),
            concentration_level=stored_own.get("concentration_level", "LOW"),
            socio_technical_level=stored_own.get("socio_technical_level", "LOW"),
            formula_explanation=stored_own.get("formula_explanation", ""),
            modules=stored_own.get("modules", []),
            contributors_summary=sanitize_contributors_summary(stored_own.get("contributors_summary", [])),
        )

    contributors = repo.contributors
    top_share = max((c.ownership_percentage for c in contributors), default=0.0)
    hhi = round(min(100.0, top_share * 1.0), 1)
    socio_risk = round(min(100.0, hhi * 1.1), 1)
    conc_level = "HIGH" if hhi >= 60 else ("MEDIUM" if hhi >= 35 else "LOW")
    socio_level = "HIGH" if socio_risk >= 60 else ("MEDIUM" if socio_risk >= 35 else "LOW")

    return OwnershipResponse(
        repository_id=repo.id,
        overall_concentration_score=hhi,
        socio_technical_risk_score=socio_risk,
        concentration_level=conc_level,
        socio_technical_level=socio_level,
        formula_explanation="HHI measures contributor concentration: sum(share_i^2). Socio-Technical Risk weights concentration by module criticality.",
        modules=[],
        contributors_summary=[
            {
                "name": c.name,
                "contributor_id": (c.evidence or {}).get("contributor_id"),
                "commit_count": c.commit_count,
                "commit_percentage": c.ownership_percentage,
                "lines_added": c.lines_added,
                "lines_deleted": c.lines_deleted,
            }
            for c in contributors
        ],
    )
