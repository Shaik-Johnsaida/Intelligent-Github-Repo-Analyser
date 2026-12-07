from app.contract_analysis.api_detector import APIDetector
from app.contract_analysis.consistency_helpers import (
    check_cicd_workflows,
    check_env_vars,
    check_openapi_endpoints,
    check_readme_endpoints,
)
from app.contract_analysis.doc_parser import DocAndContractParser


class ContractConsistencyChecker:
    """
    Validates cross-artifact contract consistency and tracks audit coverage.
    Reports artifacts examined, contracts verified, checks passed, failed, and skipped.
    """

    @classmethod
    def check_consistency(cls, repo_path: str, files_list: list[dict]) -> dict:
        artifacts_examined: list[str] = []
        skipped_checks: list[str] = []

        code_endpoints = APIDetector.scan_repository_endpoints(repo_path, files_list)
        artifacts_examined.extend(list({e["file"] for e in code_endpoints}))

        readme = DocAndContractParser.parse_readme(repo_path)
        if readme.get("has_readme"):
            artifacts_examined.append(readme["file"])
        else:
            skipped_checks.append("No README/documentation file found; documentation contract checks skipped.")

        openapi_specs = DocAndContractParser.parse_openapi_specs(repo_path)
        artifacts_examined.extend(spec["file"] for spec in openapi_specs)
        if not openapi_specs:
            skipped_checks.append("No OpenAPI/Swagger specifications detected; API schema consistency checks skipped.")

        configs = DocAndContractParser.parse_env_configs(repo_path)
        artifacts_examined.extend(configs.get("config_files", []))
        if not configs.get("config_files"):
            skipped_checks.append("No .env.example or compose configuration manifests detected; configuration checks skipped.")

        workflows = DocAndContractParser.parse_cicd_workflows(repo_path)
        artifacts_examined.extend(wf["file"] for wf in workflows)
        if not workflows:
            skipped_checks.append("No .github/workflows directory detected; CI/CD pipeline verification skipped.")

        code_ep_set = {f"{e['method']} {e['path'].rstrip('/')}": e for e in code_endpoints}
        readme_ep_set = {f"{e['method']} {e['path'].rstrip('/')}": e for e in readme.get("endpoints", [])}
        openapi_ep_set = {
            f"{e['method']} {e['path'].rstrip('/')}": {**e, "spec_file": spec["file"]}
            for spec in openapi_specs
            for e in spec.get("endpoints", [])
        }

        findings: list[dict] = []
        contracts_checked = 0
        checks_passed = 0

        for sub_findings, checked, passed in (
            check_readme_endpoints(readme_ep_set, code_ep_set, bool(code_endpoints)),
            check_openapi_endpoints(openapi_ep_set, code_ep_set, bool(code_endpoints)),
            check_env_vars(readme, configs),
            check_cicd_workflows(workflows, repo_path, files_list),
        ):
            findings.extend(sub_findings)
            contracts_checked += checked
            checks_passed += passed

        unique_artifacts = list(dict.fromkeys(artifacts_examined))
        if len(unique_artifacts) >= 4 and len(skipped_checks) <= 1:
            coverage_assessment = "COMPREHENSIVE"
        elif len(unique_artifacts) >= 2:
            coverage_assessment = "PARTIAL"
        else:
            coverage_assessment = "LIMITED"

        return {
            "total_findings": len(findings),
            "high_severity_count": sum(1 for f in findings if f["severity"] == "HIGH"),
            "findings": findings,
            "coverage": {
                "assessment": coverage_assessment,
                "artifacts_examined": unique_artifacts,
                "artifacts_examined_count": len(unique_artifacts),
                "contracts_checked": contracts_checked,
                "checks_passed": checks_passed,
                "checks_failed": len(findings),
                "skipped_checks": skipped_checks,
            },
        }
