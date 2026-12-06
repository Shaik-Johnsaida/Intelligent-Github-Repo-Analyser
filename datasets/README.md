# Datasets Folder

This folder stores exported structured datasets derived from the live public GitHub repositories analyzed by **Intelligent GitHub Repository Analyzer**.

> **Privacy Note:** Contributor email addresses are never extracted or stored in any CSV dataset.

## Files in This Folder

| File | Description |
| :--- | :--- |
| `curated_benchmark_repos.csv` | The 4 curated Low-Risk and High-Risk public GitHub benchmark repositories configured in the UI (`tiangolo/typer`, `tiangolo/sqlmodel`, `s0md3v/XSStrike`, `soimort/you-get`). |
| `repository_summaries.csv` | Repository-level risk scores, all 7 dimension scores, commit/LOC/contributor totals, test protection ratios, and 5-fold CV evaluation metrics for all analyzed repositories in SQLite. |
| `file_defect_ml_dataset.csv` | Combined per-file feature and binary label dataset (`defect_label = 1` if `bug_fix_count > 0`, `0` otherwise) matching the signals used by `AblationStudyEngine` and snapshot comparisons. |
| `repos/<owner>_<repo>_files.csv` | Individual per-repository per-file feature & label datasets extracted from each repository's latest snapshot. |
| `export_datasets.py` | Standalone export script to regenerate all CSV datasets from `data/repo_intelligence.db` after analyzing additional repositories. |

## Regenerating CSVs After Analyzing New Repos

From the project root:

```powershell
backend\.venv\Scripts\python.exe datasets\export_datasets.py
```

## Column Schema for `file_defect_ml_dataset.csv`

- `repository`: Normalized `owner/name` repository identifier
- `commit_sha`: Short 12-character analyzed HEAD commit SHA
- `file_path`: Relative path of the source file inside the repository
- `complexity`: Cyclomatic complexity of the file
- `commit_count`: Number of historical commits modifying the file (within `CLONE_DEPTH=500`)
- `has_test`: `1` if paired/covered by automated tests, `0` otherwise
- `top_owner_share`: Highest contributor commit share percentage (`0–100`) in that directory/module
- `intrinsic_risk`: Node intrinsic risk score (`0–100`)
- `fix_priority_score`: Multi-signal remediation priority score (`0–100`)
- `bug_fix_count`: Number of defect-fix commits touching the file (excluded from ML feature vectors during cross-validation to prevent target leakage)
- `defect_label`: Binary target (`1` = historically defect-remediated, `0` = clean/maintenance-only)
