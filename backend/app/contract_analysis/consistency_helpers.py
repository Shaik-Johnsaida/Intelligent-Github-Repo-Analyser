from app.contract_analysis.consistency_env_cicd_helpers import (
    check_cicd_workflows,
    check_env_vars,
)

__all__ = [
    "check_readme_endpoints",
    "check_openapi_endpoints",
    "check_env_vars",
    "check_cicd_workflows",
]


def check_readme_endpoints(readme_ep_set: dict, code_ep_set: dict, has_code_endpoints: bool) -> tuple[list[dict], int, int]:
    findings: list[dict] = []
    checked = 0
    passed = 0
    for ep_key, r_info in readme_ep_set.items():
        checked += 1
        if ep_key in code_ep_set:
            passed += 1
        elif has_code_endpoints:
            similar = [k for k in code_ep_set if r_info["path"].split("/")[-1] == k.split("/")[-1]]
            if similar:
                findings.append({
                    "finding_type": "API Endpoint Mismatch",
                    "artifact_a": r_info["source"],
                    "artifact_b": code_ep_set[similar[0]]["file"],
                    "conflict": f"Endpoint documented as '{ep_key}' in {r_info['source']}, but implemented as '{similar[0]}' in source code.",
                    "evidence": {"doc_endpoint": ep_key, "code_endpoint": similar[0]},
                    "severity": "HIGH",
                })
            else:
                findings.append({
                    "finding_type": "Documented Endpoint Missing from Source",
                    "artifact_a": r_info["source"],
                    "artifact_b": "Source Code",
                    "conflict": f"Documented endpoint '{ep_key}' in {r_info['source']} does not exist in detected source routes.",
                    "evidence": {"documented_endpoint": ep_key},
                    "severity": "MEDIUM",
                })
    return findings, checked, passed


def check_openapi_endpoints(openapi_ep_set: dict, code_ep_set: dict, has_code_endpoints: bool) -> tuple[list[dict], int, int]:
    findings: list[dict] = []
    checked = 0
    passed = 0
    for ep_key, o_info in openapi_ep_set.items():
        checked += 1
        if ep_key in code_ep_set:
            passed += 1
        elif has_code_endpoints:
            findings.append({
                "finding_type": "OpenAPI Specification Mismatch",
                "artifact_a": o_info["spec_file"],
                "artifact_b": "Source Code",
                "conflict": f"OpenAPI defines '{ep_key}' which has no matching implementation in source code routes.",
                "evidence": {"spec_endpoint": ep_key, "spec_file": o_info["spec_file"]},
                "severity": "HIGH",
            })
    return findings, checked, passed
