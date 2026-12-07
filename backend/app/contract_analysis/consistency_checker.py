from app.contract_analysis.consistency_artifact_helpers import gather_contract_artifacts
from app.contract_analysis.consistency_helpers import (
    check_cicd_workflows,
    check_env_vars,
    check_openapi_endpoints,
    check_readme_endpoints,
)


def _assess_coverage_level(unique_artifacts: list[str], skipped_checks: list[str]) -> str:
    if len(unique_artifacts) >= 4 and len(skipped_checks) <= 1:
        return "COMPREHENSIVE"
    return "PARTIAL" if len(unique_artifacts) >= 2 else "LIMITED"


class ContractConsistencyChecker:
    """
    Validates cross-artifact contract consistency and tracks audit coverage.
    Reports artifacts examined, contracts verified, checks passed, failed, and skipped.
    """

    @classmethod
    def check_consistency(cls, repo_path: str, files_list: list[dict]) -> dict:
        ctx = gather_contract_artifacts(repo_path, files_list)
        code_ep_set = {f"{e['method']} {e['path'].rstrip('/')}": e for e in ctx["code_endpoints"]}
        readme_ep_set = {f"{e['method']} {e['path'].rstrip('/')}": e for e in ctx["readme"].get("endpoints", [])}
        openapi_ep_set = {
            f"{e['method']} {e['path'].rstrip('/')}": {**e, "spec_file": spec["file"]}
            for spec in ctx["openapi_specs"]
            for e in spec.get("endpoints", [])
        }

        checks = [
            check_readme_endpoints(readme_ep_set, code_ep_set, bool(ctx["code_endpoints"])),
            check_openapi_endpoints(openapi_ep_set, code_ep_set, bool(ctx["code_endpoints"])),
            check_env_vars(ctx["readme"], ctx["configs"]),
            check_cicd_workflows(ctx["workflows"], repo_path, files_list),
        ]
        findings = [f for sub, _, _ in checks for f in sub]
        contracts_checked = sum(c for _, c, _ in checks)
        checks_passed = sum(p for _, _, p in checks)
        unique_artifacts = ctx["artifacts"]

        return {
            "total_findings": len(findings),
            "high_severity_count": sum(1 for f in findings if f["severity"] == "HIGH"),
            "findings": findings,
            "coverage": {
                "assessment": _assess_coverage_level(unique_artifacts, ctx["skipped"]),
                "artifacts_examined": unique_artifacts,
                "artifacts_examined_count": len(unique_artifacts),
                "contracts_checked": contracts_checked,
                "checks_passed": checks_passed,
                "checks_failed": len(findings),
                "skipped_checks": ctx["skipped"],
            },
        }
