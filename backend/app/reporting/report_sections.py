from app.reporting.report_validation_sections import (
    format_ablation_section,
    format_contract_section,
)

__all__ = [
    "format_executive_section",
    "format_fingerprint_section",
    "format_timeline_section",
    "format_ownership_section",
    "format_propagation_section",
    "format_fix_priority_section",
    "format_contract_section",
    "format_ablation_section",
]


def format_executive_section(
    owner: str,
    name: str,
    url: str,
    gen_time: str,
    fingerprint: dict,
    contracts: dict,
    fix_priorities: list[dict],
) -> list[str]:
    overall_score = fingerprint.get("overall_score", 0.0)
    overall_level = fingerprint.get("overall_level", "LOW")
    cov = contracts.get("coverage") or {}
    crit_count = len([f for f in fix_priorities if f.get("priority") == "CRITICAL"])
    return [
        f"# Repository Intelligence Report: {owner}/{name}",
        f"*Generated: {gen_time}*",
        f"*Target URL: {url}*",
        "",
        "## 1. Executive Summary",
        f"- **Overall Repository Risk**: {overall_level} ({overall_score}/100)",
        f"- **Confidence Assessment**: {fingerprint.get('confidence', 'HIGH')}",
        f"- **Summary**: {fingerprint.get('summary', '')}",
        f"- **Contract Inconsistencies Detected**: {contracts.get('total_findings', 0)} ({contracts.get('high_severity_count', 0)} high severity)",
        f"- **Contract Audit Coverage**: {cov.get('assessment', 'COMPREHENSIVE')} ({cov.get('contracts_checked', 0)} contracts verified across {cov.get('artifacts_examined_count', 0)} artifacts)",
        f"- **Critical Remediations Identified**: {crit_count}",
        "",
    ]


def format_fingerprint_section(fingerprint: dict) -> list[str]:
    lines = [
        "## 2. Repository Risk Fingerprint (7 Orthogonal Dimensions)",
        "| Dimension | Score | Level | Normalization Formula | Primary Evidence | Responsible Components |",
        "| :--- | :--- | :--- | :--- | :--- | :--- |",
    ]
    for dim in (fingerprint.get("dimensions") or {}).values():
        ev_list = dim.get("evidence") or ["N/A"]
        ev = ev_list[0].replace("|", "/")
        formula = ((dim.get("metrics") or {}).get("formula") or "bounded density").replace("|", "/")
        resp = ", ".join(dim.get("responsible_components", [])[:2]) or "None"
        lines.append(
            f"| {dim.get('name')} | {dim.get('score')}/100 | {dim.get('level')} | `{formula}` | {ev} | `{resp}` |"
        )
    lines.append("")
    return lines


def format_timeline_section(timeline: dict) -> list[str]:
    lines = [
        "## 3. Historical Risk Evolution & Correlated Root Causes",
        f"**Longitudinal Trajectory**: `{timeline.get('overall_trend', 'STABLE')}`",
        f"*{timeline.get('trajectory_summary', '')}*",
        "",
        "> **Methodological Distinction**: The **Overall Repository Risk** (Section 2) represents a holistic 7-dimension architectural and socio-technical health audit of the current snapshot. In contrast, the **Period Velocity Risk** below measures temporal release stress, code churn surges, defect repair pressure, and author concentration strictly within each individual calendar month.",
        "",
        "| Period (YYYY-MM) | Milestone Commit | Period Velocity Score | Delta | Monthly Signal Shift & Correlated Evidence |",
        "| :--- | :--- | :--- | :--- | :--- |",
    ]
    for pt in timeline.get("timeline", [])[-8:]:
        shift_note = (
            pt.get("shift_explanation")
            or "; ".join(c.get("description", "") for c in pt.get("root_cause_analysis", []))
            or "Routine incremental changes"
        )
        lines.append(
            f"| {pt.get('period')} | `{pt.get('commit_hash', 'N/A')}` | {pt.get('risk_score')}/100 | {pt.get('risk_delta'):+0.1f} | {shift_note} |"
        )
    lines.append("")
    return lines


def format_ownership_section(ownership: dict) -> list[str]:
    lines = [
        "## 4. Developer Knowledge Concentration & Socio-Technical Risk",
        f"- **Ownership Concentration (HHI)**: {ownership.get('overall_concentration_score', 0)}/100 ({ownership.get('concentration_level', 'LOW')})",
        f"- **Socio-Technical Risk**: {ownership.get('socio_technical_risk_score', 0)}/100 ({ownership.get('socio_technical_level', 'LOW')})",
        f"- **Methodological Distinction**: {ownership.get('formula_explanation', 'HHI measures pure contributor distribution; Socio-Technical Risk weights concentration by module criticality.')}",
        f"- **Concentrated Critical Modules**: {len(ownership.get('critical_concentrated_modules', []))}",
        "",
        "| Source Module | Criticality | Top Contributor | Contributor Share | Module HHI | Knowledge Risk |",
        "| :--- | :--- | :--- | :--- | :--- | :--- |",
    ]
    for mod in ownership.get("modules", [])[:8]:
        lines.append(
            f"| `{mod.get('module_path')}` | {mod.get('criticality')} | {mod.get('top_contributor')} | {mod.get('top_contributor_share')}% | {mod.get('module_hhi', 0)} | {mod.get('knowledge_concentration_risk')} |"
        )
    lines.append("")
    return lines


def format_propagation_section(graph_data: dict) -> list[str]:
    lines = [
        "## 5. Risk Propagation & Potential Blast Radius",
        "Downstream blast radius is calculated strictly from transitive graph dependents, separating local component risk from propagation impact. Edges follow downstream dependency propagation.",
        "",
        "| Target Source Component | Intrinsic Risk | Propagation Impact | Blast Scope | Direct Dependents | Transitive Descendants |",
        "| :--- | :--- | :--- | :--- | :--- | :--- |",
    ]
    for br in graph_data.get("blast_radius_summary", [])[:6]:
        lines.append(
            f"| `{br.get('target_file')}` | {br.get('intrinsic_risk_score', 0)}/100 | {br.get('propagation_impact_score', 0)}/100 | **{br.get('scope_estimate')}** | {len(br.get('direct_affected', []))} | {len(br.get('potentially_affected', []))} |"
        )
    lines.append("")
    return lines


def format_fix_priority_section(fix_priorities: list[dict]) -> list[str]:
    lines = [
        "## 6. Multi-Signal Fix-Priority Ranking",
        "| Rank | Priority | Component | Current Score | Post-Fix Score | Estimated Reduction | Effort | Specific Diagnosis & Recommendation |",
        "| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
    ]
    for item in fix_priorities[:8]:
        current = item.get("risk_score", 0)
        reduction = item.get("risk_reduction_potential", round(current * 0.65, 1))
        postfix = item.get("post_remediation_score") or round(max(5.0, current - reduction), 1)
        reduction_pct = item.get("risk_reduction_pct") or round((reduction / max(current, 1.0)) * 100, 1)
        effort = item.get("remediation_effort", "MED")
        rec = item.get("recommended_investigation", "")
        lines.append(
            f"| #{item.get('rank')} | **{item.get('priority')}** | `{item.get('target_path')}` | {current} | {postfix} | +{reduction} pts ({reduction_pct}%) | {effort} | *{rec}* |"
        )
    lines.append("")
    return lines

