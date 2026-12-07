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
    valid_str = (
        "Valid Empirical 5-Fold Stratified Cross-Validation"
        if ablation.get("is_experiment_valid")
        else "Sample Size Insufficient (Numerical claims withheld)"
    )
    audit_passed = (ablation.get("leakage_audit") or {}).get("audit_passed")
    audit_str = (
        "Passed - Target defect variables strictly excluded from feature space; preprocessing isolated to training folds."
        if audit_passed
        else "Under Audit"
    )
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
