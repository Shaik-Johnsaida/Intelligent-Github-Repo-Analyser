"""
Exports real repository benchmark summaries and per-file ML feature/label datasets
from the analyzed SQLite/PostgreSQL database into clean CSV files inside datasets/.

Usage (from project root):
    backend\\.venv\\Scripts\\python.exe datasets\\export_datasets.py
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT_DIR / "backend"
DATASETS_DIR = Path(__file__).resolve().parent
REPOS_CSV_DIR = DATASETS_DIR / "repos"

sys.path.insert(0, str(BACKEND_DIR))

from app.database import SessionLocal  # noqa: E402
from app.models.repository import Repository  # noqa: E402
from app.models.snapshot import AnalysisSnapshot  # noqa: E402

CURATED_BENCHMARKS = [
    {
        "group": "low-risk",
        "repo": "tiangolo/typer",
        "url": "https://github.com/tiangolo/typer",
        "expected_score": 20,
        "expected_level": "LOW",
        "description": "Modern Python CLI framework built on type hints with modular code and tests.",
    },
    {
        "group": "low-risk",
        "repo": "tiangolo/sqlmodel",
        "url": "https://github.com/tiangolo/sqlmodel",
        "expected_score": 20,
        "expected_level": "LOW",
        "description": "SQL databases in Python combining SQLAlchemy and Pydantic with focused modules.",
    },
    {
        "group": "high-risk",
        "repo": "s0md3v/XSStrike",
        "url": "https://github.com/s0md3v/XSStrike",
        "expected_score": 69,
        "expected_level": "HIGH",
        "description": "Security testing suite with dense parsing logic and limited automated test coverage.",
    },
    {
        "group": "high-risk",
        "repo": "soimort/you-get",
        "url": "https://github.com/soimort/you-get",
        "expected_score": 54,
        "expected_level": "HIGH",
        "description": "Multi-extractor CLI downloader with large module surface and high historical churn.",
    },
]


def export_all() -> None:
    DATASETS_DIR.mkdir(parents=True, exist_ok=True)
    REPOS_CSV_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Curated benchmark repositories CSV
    curated_path = DATASETS_DIR / "curated_benchmark_repos.csv"
    with curated_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(
            fh,
            fieldnames=["group", "repo", "url", "expected_score", "expected_level", "description"],
        )
        writer.writeheader()
        writer.writerows(CURATED_BENCHMARKS)

    db = SessionLocal()
    try:
        repos = (
            db.query(Repository)
            .filter(Repository.status == "completed")
            .order_by(Repository.id.asc())
            .all()
        )

        summary_rows: list[dict] = []
        combined_ml_rows: list[dict] = []

        for repo in repos:
            stats = repo.stats or {}
            fp = repo.risk_fingerprint
            ablation = stats.get("ablation") or {}
            ab_results = ablation.get("ablation_results") or []
            full_ab = ab_results[-1] if ab_results else {}

            latest_snap = (
                db.query(AnalysisSnapshot)
                .filter(AnalysisSnapshot.repo_id == repo.id)
                .order_by(AnalysisSnapshot.created_at.desc(), AnalysisSnapshot.id.desc())
                .first()
            )
            dims = latest_snap.dimension_scores if latest_snap else (fp.dimensions if fp else {})

            def _dim_score(key: str) -> str | float:
                val = dims.get(key)
                if isinstance(val, dict):
                    return val.get("score", "")
                if isinstance(val, (int, float)):
                    return val
                return ""

            summary_rows.append({
                "repo_id": repo.id,
                "owner": repo.owner,
                "name": repo.name,
                "url": repo.url,
                "commit_sha": (latest_snap.commit_sha if latest_snap else stats.get("commit_sha", ""))[:12],
                "overall_risk_score": round(fp.overall_score, 1) if fp else "",
                "overall_risk_level": fp.overall_level if fp else "",
                "structural_score": _dim_score("structural"),
                "defect_score": _dim_score("defect"),
                "technical_debt_score": _dim_score("technical_debt"),
                "test_score": _dim_score("test"),
                "change_volatility_score": _dim_score("change_volatility"),
                "dependency_score": _dim_score("dependency"),
                "socio_technical_score": _dim_score("socio_technical"),
                "total_files": stats.get("total_files", 0),
                "source_files_count": stats.get("source_files_count", 0),
                "total_loc": stats.get("total_loc", 0),
                "total_commits": stats.get("total_commits", 0),
                "total_contributors": stats.get("total_contributors", 0),
                "test_protection_ratio": stats.get("test_protection_ratio", 0.0),
                "ablation_valid": ablation.get("is_experiment_valid", False),
                "ablation_sample_size": ablation.get("sample_size", 0),
                "ablation_full_f1": full_ab.get("f1_score", ""),
                "ablation_full_pr_auc": full_ab.get("pr_auc", ""),
            })

            if latest_snap and latest_snap.file_signals:
                repo_slug = f"{repo.owner}_{repo.name}".replace("/", "_")
                per_repo_rows: list[dict] = []
                for sig in latest_snap.file_signals:
                    bug_fixes = int(sig.get("bug_fix_count", 0))
                    row = {
                        "repository": f"{repo.owner}/{repo.name}",
                        "commit_sha": latest_snap.commit_sha[:12],
                        "file_path": sig.get("path", ""),
                        "complexity": int(sig.get("complexity", 1)),
                        "commit_count": int(sig.get("commit_count", 0)),
                        "has_test": int(bool(sig.get("has_test", False))),
                        "top_owner_share": float(sig.get("top_owner_share", 0.0)),
                        "intrinsic_risk": float(sig.get("intrinsic_risk", 0.0)),
                        "fix_priority_score": float(sig.get("fix_priority_score", 0.0)),
                        "bug_fix_count": bug_fixes,
                        "defect_label": 1 if bug_fixes > 0 else 0,
                    }
                    per_repo_rows.append(row)
                    combined_ml_rows.append(row)

                per_repo_path = REPOS_CSV_DIR / f"{repo_slug}_files.csv"
                with per_repo_path.open("w", newline="", encoding="utf-8") as fh:
                    writer = csv.DictWriter(fh, fieldnames=list(per_repo_rows[0].keys()))
                    writer.writeheader()
                    writer.writerows(per_repo_rows)

        # 2. Repository-level summary dataset CSV
        summary_path = DATASETS_DIR / "repository_summaries.csv"
        if summary_rows:
            with summary_path.open("w", newline="", encoding="utf-8") as fh:
                writer = csv.DictWriter(fh, fieldnames=list(summary_rows[0].keys()))
                writer.writeheader()
                writer.writerows(summary_rows)

        # 3. Combined per-file ML training/evaluation dataset CSV
        ml_path = DATASETS_DIR / "file_defect_ml_dataset.csv"
        if combined_ml_rows:
            with ml_path.open("w", newline="", encoding="utf-8") as fh:
                writer = csv.DictWriter(fh, fieldnames=list(combined_ml_rows[0].keys()))
                writer.writeheader()
                writer.writerows(combined_ml_rows)

        print(f"curated_benchmark_repos.csv: {len(CURATED_BENCHMARKS)} rows")
        print(f"repository_summaries.csv: {len(summary_rows)} rows")
        print(f"file_defect_ml_dataset.csv: {len(combined_ml_rows)} rows")
    finally:
        db.close()


if __name__ == "__main__":
    export_all()
