from app.contract_analysis.api_detector import APIDetector
from app.contract_analysis.doc_parser import DocAndContractParser


def gather_contract_artifacts(repo_path: str, files_list: list[dict]) -> dict:
    artifacts: list[str] = []
    skipped: list[str] = []

    code_endpoints = APIDetector.scan_repository_endpoints(repo_path, files_list)
    artifacts.extend({e["file"] for e in code_endpoints})

    readme = DocAndContractParser.parse_readme(repo_path)
    if readme.get("has_readme"):
        artifacts.append(readme["file"])
    else:
        skipped.append("No README/documentation file found; documentation contract checks skipped.")

    openapi_specs = DocAndContractParser.parse_openapi_specs(repo_path)
    artifacts.extend(spec["file"] for spec in openapi_specs)
    if not openapi_specs:
        skipped.append("No OpenAPI/Swagger specifications detected; API schema consistency checks skipped.")

    configs = DocAndContractParser.parse_env_configs(repo_path)
    artifacts.extend(configs.get("config_files", []))
    if not configs.get("config_files"):
        skipped.append("No .env.example or compose configuration manifests detected; configuration checks skipped.")

    workflows = DocAndContractParser.parse_cicd_workflows(repo_path)
    artifacts.extend(wf["file"] for wf in workflows)
    if not workflows:
        skipped.append("No .github/workflows directory detected; CI/CD pipeline verification skipped.")

    return {
        "code_endpoints": code_endpoints,
        "readme": readme,
        "openapi_specs": openapi_specs,
        "configs": configs,
        "workflows": workflows,
        "artifacts": list(dict.fromkeys(artifacts)),
        "skipped": skipped,
    }
