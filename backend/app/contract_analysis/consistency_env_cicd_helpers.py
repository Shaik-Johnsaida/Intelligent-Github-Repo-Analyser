from pathlib import Path


def check_env_vars(readme: dict, configs: dict) -> tuple[list[dict], int, int]:
    findings: list[dict] = []
    checked = 0
    passed = 0
    if not (readme.get("has_readme") and configs.get("config_files")):
        return findings, checked, passed
    declared_env = set(configs["declared_vars"])
    for var in readme.get("env_vars", []):
        if var.startswith(("API_", "DB_", "DATABASE_", "SECRET_", "PORT", "HOST", "JWT_", "APP_")):
            checked += 1
            if var in declared_env:
                passed += 1
            else:
                findings.append({
                    "finding_type": "Missing Configuration Contract",
                    "artifact_a": readme["file"],
                    "artifact_b": configs["config_files"][0],
                    "conflict": f"Environment variable '{var}' documented in {readme['file']} is missing from {configs['config_files'][0]}.",
                    "evidence": {"variable": var, "doc_file": readme["file"], "config_file": configs["config_files"][0]},
                    "severity": "MEDIUM",
                })
    return findings, checked, passed


def check_cicd_workflows(workflows: list[dict], repo_path: str, files_list: list[dict]) -> tuple[list[dict], int, int]:
    findings: list[dict] = []
    checked = 0
    passed = 0
    root = Path(repo_path)
    has_tests_on_disk = (root / "tests").exists() or any("test" in f["path"].lower() for f in files_list)
    for wf in workflows:
        content = wf["raw"]
        for test_cmd in ("pytest", "npm test", "npm run test", "go test", "cargo test"):
            if test_cmd in content:
                checked += 1
                if test_cmd.startswith("pytest") and not has_tests_on_disk:
                    findings.append({
                        "finding_type": "CI/CD Test Script Inconsistency",
                        "artifact_a": wf["file"],
                        "artifact_b": "Repository Structure",
                        "conflict": f"CI/CD workflow '{wf['file']}' runs 'pytest' but no test directory or test files exist in the repository.",
                        "evidence": {"workflow": wf["file"], "command": "pytest"},
                        "severity": "HIGH",
                    })
                else:
                    passed += 1
    return findings, checked, passed
