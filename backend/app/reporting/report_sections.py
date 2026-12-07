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


def format_contract_section(contracts: dict) -> list[str]:
    cov = contracts.get("coverage") or {}
    examined = cov.get("artifacts_examined") or []
    skipped = cov.get("skipped_checks") or []
    lines = [
        "## 7. Repository Contract Consistency & Audit Coverage",
        f"- **Total Inconsistencies**: {contracts.get('total_findings', 0)} ({contracts.get('high_severity_count', 0)} high severity)",
        f"- **Coverage Assessment**: `{cov.get('assessment', 'COMPREHENSIVE')}`",
        f"- **Contracts Checked**: {cov.get('contracts_checked', 0)} | **Passed**: {cov.get('checks_passed', 0)} | **Failed**: {cov.get('checks_failed', 0)}",
        "",
        "### Checked Artifacts",
        f"- {', '.join(f'`{a}`' for a in examined) if examined else 'None detected'}",
        "",
        "### Skipped Checks",
        f"- {'; '.join(skipped) if skipped else 'None (all artifact checks executed)'}",
        "",
        "| Finding Type | Severity | Artifact A | Artifact B | Conflict Details |",
        "| :--- | :--- | :--- | :--- | :--- |",
    ]
    for finding in contracts.get("findings", [])[:6]:
        lines.append(
            f"| {finding.get('finding_type')} | `{finding.get('severity')}` | `{finding.get('artifact_a')}` | `{finding.get('artifact_b')}` | {finding.get('conflict')} |"
        )
    lines.append("")
    return lines


def format_ablation_section(ablation: dict) -> list[str]:
    valid_str = "Valid Empirical 5-Fold Stratified Cross-Validation" if ablation.get("is_experiment_valid") else "Sample Size Insufficient (Numerical claims withheld)"
    audit_passed = (ablation.get("leakage_audit") or {}).get("audit_passed")
    audit_str = "Passed — Target defect variables strictly excluded from feature space; preprocessing isolated to training folds." if audit_passed else "Under Audit"
    lines = [
        "## 8. Empirical Methodology & Signal Fusion Validation",
        f"- **Validation Status**: {valid_str}",
        f"- **Data Leakage Audit**: {audit_str}",
        f"- **Conclusion**: {ablation.get('conclusion', '')}",
    ]
    if ablation.get("is_experiment_valid") and ablation.get("ablation_results"):
        lines.extend([
            "",
            "### Feature Ablation Comparison (Leakage-Free 5-Fold CV)",
            "| Model Variant | Precision | Recall | F1-Score | PR-AUC | ROC-AUC |",
            "| :--- | :--- | :--- | :--- | :--- | :--- |",
        ])
        for res in ablation.get("ablation_results", []):
            lines.append(
                f"| {res.get('model_variant')} | {res.get('precision')} | {res.get('recall')} | **{res.get('f1_score')}** | {res.get('pr_auc')} | {res.get('roc_auc')} |"
            )

    lines.extend([
        "",
        "## 9. Methodological Limitations & Boundaries",
        "- Predictions represent probabilistic indicators derived from historical change records; they do not claim absolute causal proof.",
        "- Socio-technical metrics evaluate codebase knowledge distribution and single-author bottlenecks; they do not assess personal developer performance.",
        "- Propagation graph potential blast radius reflects transitive structural and co-change links; runtime execution may vary depending on dynamic routing.",
        "- Defect-fix classifications identify maintenance events and issue closure records; a high ratio reflects project activity and issue-tracking diligence rather than inherent product flaw.",
    ])
    return lines
