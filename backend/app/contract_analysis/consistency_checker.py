from pathlib import Path
from app.contract_analysis.api_detector import APIDetector
from app.contract_analysis.doc_parser import DocAndContractParser

class ContractConsistencyChecker:
    """Detects cross-artifact inconsistencies between Code, Docs, OpenAPI, Config, and CI/CD."""

    @classmethod
    def check_consistency(cls, repo_path: str, files_list: list[dict]) -> dict:
        findings = []

        # 1. Gather all artifacts
        code_endpoints = APIDetector.scan_repository_endpoints(repo_path, files_list)
        readme = DocAndContractParser.parse_readme(repo_path)
        openapi_specs = DocAndContractParser.parse_openapi_specs(repo_path)
        configs = DocAndContractParser.parse_env_configs(repo_path)
        workflows = DocAndContractParser.parse_cicd_workflows(repo_path)

        code_ep_set = {f"{e['method']} {e['path'].rstrip('/')}": e for e in code_endpoints}
        readme_ep_set = {f"{e['method']} {e['path'].rstrip('/')}": e for e in readme.get("endpoints", [])}

        openapi_ep_set = {}
        for spec in openapi_specs:
            for e in spec.get("endpoints", []):
                openapi_ep_set[f"{e['method']} {e['path'].rstrip('/')}"] = {**e, "spec_file": spec["file"]}

        # Check 1: README documented endpoint missing or mismatched in source code
        for ep_key, r_info in readme_ep_set.items():
            if ep_key not in code_endpoints and code_endpoints:
                # Check for subtle path difference (e.g., /api/users vs /users)
                similar = [k for k in code_ep_set.keys() if r_info["path"].split("/")[-1] == k.split("/")[-1]]
                if similar:
                    findings.append({
                        "finding_type": "API Endpoint Mismatch",
                        "artifact_a": r_info["source"],
                        "artifact_b": code_ep_set[similar[0]]["file"],
                        "conflict": f"Endpoint documented as '{ep_key}' in {r_info['source']}, but implemented as '{similar[0]}' in source code.",
                        "evidence": {"doc_endpoint": ep_key, "code_endpoint": similar[0]},
                        "severity": "HIGH"
                    })
                else:
                    findings.append({
                        "finding_type": "Documented Endpoint Missing from Source",
                        "artifact_a": r_info["source"],
                        "artifact_b": "Source Code",
                        "conflict": f"Documented endpoint '{ep_key}' in {r_info['source']} does not exist in detected source routes.",
                        "evidence": {"documented_endpoint": ep_key},
                        "severity": "MEDIUM"
                    })

        # Check 2: OpenAPI spec mismatch with Source Code
        for ep_key, o_info in openapi_ep_set.items():
            if ep_key not in code_ep_set and code_endpoints:
                findings.append({
                    "finding_type": "OpenAPI Specification Mismatch",
                    "artifact_a": o_info["spec_file"],
                    "artifact_b": "Source Code",
                    "conflict": f"OpenAPI defines '{ep_key}' which has no matching implementation in source code routes.",
                    "evidence": {"spec_endpoint": ep_key, "spec_file": o_info["spec_file"]},
                    "severity": "HIGH"
                })

        # Check 3: Documented Environment Variables Missing from Configuration
        if readme.get("has_readme") and configs.get("config_files"):
            declared_env = set(configs["declared_vars"])
            for var in readme.get("env_vars", []):
                # Only check relevant env-var-looking tokens
                if var.startswith(("API_", "DB_", "DATABASE_", "SECRET_", "PORT", "HOST", "JWT_", "APP_")):
                    if var not in declared_env:
                        findings.append({
                            "finding_type": "Missing Configuration Contract",
                            "artifact_a": readme["file"],
                            "artifact_b": configs["config_files"][0],
                            "conflict": f"Environment variable '{var}' documented in {readme['file']} is missing from {configs['config_files'][0]}.",
                            "evidence": {"variable": var, "doc_file": readme["file"], "config_file": configs["config_files"][0]},
                            "severity": "MEDIUM"
                        })

        # Check 4: CI/CD workflow references missing scripts or files
        root = Path(repo_path)
        for wf in workflows:
            content = wf["raw"]
            for test_cmd in ("pytest", "npm test", "npm run test", "go test", "cargo test"):
                if test_cmd in content:
                    if test_cmd.startswith("pytest") and not (root / "tests").exists() and not any("test" in f["path"].lower() for f in files_list):
                        findings.append({
                            "finding_type": "CI/CD Test Script Inconsistency",
                            "artifact_a": wf["file"],
                            "artifact_b": "Repository Structure",
                            "conflict": f"CI/CD workflow '{wf['file']}' runs 'pytest' but no test directory or test files exist in the repository.",
                            "evidence": {"workflow": wf["file"], "command": "pytest"},
                            "severity": "HIGH"
                        })

        return {
            "total_findings": len(findings),
            "high_severity_count": sum(1 for f in findings if f["severity"] == "HIGH"),
            "findings": findings
        }
