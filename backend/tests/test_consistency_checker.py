from app.contract_analysis.consistency_checker import ContractConsistencyChecker


def test_consistency_checker_detects_env_and_readme_mismatches(tmp_path):
    (tmp_path / "app").mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / "app" / "main.py").write_text(
        'from fastapi import FastAPI\napp = FastAPI()\n@app.get("/api/users")\ndef users():\n    return []\n',
        encoding="utf-8",
    )
    (tmp_path / "README.md").write_text(
        "# Docs\n`GET /users`\nRequires `API_SECRET_KEY`\n",
        encoding="utf-8",
    )
    (tmp_path / ".env.example").write_text("APP_ENV=dev\n", encoding="utf-8")

    files = [{"path": "app/main.py", "language": "Python", "loc": 5, "is_source_code": True}]
    res = ContractConsistencyChecker.check_consistency(str(tmp_path), files)

    finding_types = {f["finding_type"] for f in res["findings"]}
    assert "API Endpoint Mismatch" in finding_types
    assert "Missing Configuration Contract" in finding_types
    assert res["high_severity_count"] >= 1
