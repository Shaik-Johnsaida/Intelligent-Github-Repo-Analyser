from pathlib import Path
from app.contract_analysis.consistency_artifact_helpers import gather_contract_artifacts
from app.contract_analysis.consistency_env_cicd_helpers import check_cicd_workflows, check_env_vars
from app.contract_analysis.consistency_helpers import check_openapi_endpoints, check_readme_endpoints


def test_consistency_helpers_detect_mismatches_and_missing_vars(tmp_path: Path):
    f1, c1, p1 = check_readme_endpoints(
        {"GET /users": {"path": "/users", "source": "README.md"}, "POST /missing": {"path": "/missing", "source": "README.md"}},
        {"POST /users": {"file": "api.py"}},
        True,
    )
    assert c1 == 2 and p1 == 0
    assert any(x["finding_type"] == "API Endpoint Mismatch" for x in f1)

    f2, c2, p2 = check_openapi_endpoints(
        {"GET /health": {"spec_file": "openapi.json"}},
        {"GET /users": {"file": "api.py"}},
        True,
    )
    assert c2 == 1 and p2 == 0 and f2[0]["finding_type"] == "OpenAPI Specification Mismatch"

    f3, c3, p3 = check_env_vars(
        {"has_readme": True, "file": "README.md", "env_vars": ["API_KEY", "DB_HOST"]},
        {"config_files": [".env.example"], "declared_vars": ["API_KEY"]},
    )
    assert c3 == 2 and p3 == 1 and f3[0]["evidence"]["variable"] == "DB_HOST"

    f4, c4, p4 = check_cicd_workflows(
        [{"file": ".github/workflows/ci.yml", "raw": "run: pytest"}],
        str(tmp_path),
        [{"path": "app/main.py"}],
    )
    assert c4 == 1 and p4 == 0 and f4[0]["severity"] == "HIGH"

    (tmp_path / "README.md").write_text("# Sample", encoding="utf-8")
    ctx = gather_contract_artifacts(str(tmp_path), [])
    assert "README.md" in ctx["artifacts"]
