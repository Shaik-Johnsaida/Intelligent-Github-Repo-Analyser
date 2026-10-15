from datetime import datetime

class ReportGenerator:
    """Generates comprehensive evidence-based repository intelligence reports in Markdown."""

    @staticmethod
    def generate_markdown(
        repo_data: dict,
        fingerprint: dict,
        timeline: dict,
        ownership: dict,
        graph_data: dict,
        fix_priorities: list[dict],
        contracts: dict,
        ablation: dict
    ) -> str:
        name = repo_data.get("name", "Repository")
        owner = repo_data.get("owner", "Owner")
        url = repo_data.get("url", "")
        overall_score = fingerprint.get("overall_score", 0.0)
        overall_level = fingerprint.get("overall_level", "LOW")
        gen_time = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")

        lines = [
            f"# Repository Intelligence Report: {owner}/{name}",
            f"*Generated: {gen_time}*",
            f"*Target URL: {url}*",
            "",
            "## 1. Executive Summary",
            f"- **Overall Repository Risk**: {overall_level} ({overall_score}/100)",
            f"- **Confidence Assessment**: {fingerprint.get('confidence', 'HIGH')}",
            f"- **Summary**: {fingerprint.get('summary', '')}",
            f"- **Contract Inconsistencies Detected**: {contracts.get('total_findings', 0)} ({contracts.get('high_severity_count', 0)} high severity)",
            f"- **Critical Remediations Identified**: {len([f for f in fix_priorities if f.get('priority') == 'CRITICAL'])}",
            "",
            "## 2. Repository Risk Fingerprint (7 Dimensions)",
            "| Dimension | Score | Risk Level | Primary Evidence | Responsible Components |",
            "| :--- | :--- | :--- | :--- | :--- |",
        ]

        dims = fingerprint.get("dimensions", {})
        for key, dim in dims.items():
            ev = dim.get("evidence", ["N/A"])[0].replace("|", "/")
            resp = ", ".join(dim.get("responsible_components", [])[:2]) or "None"
            lines.append(f"| {dim.get('name')} | {dim.get('score')}/100 | {dim.get('level')} | {ev} | `{resp}` |")

        lines.extend([
            "",
            "## 3. Historical Risk Evolution & Root-Cause Analysis",
            f"**Overall Trajectory**: `{timeline.get('overall_trend', 'STABLE')}`",
            "",
            "| Period | Commit Hash | Risk Score | Delta | Correlated Events / Root Causes |",
            "| :--- | :--- | :--- | :--- | :--- |",
        ])

        for pt in timeline.get("timeline", [])[-6:]:
            causes = "; ".join(c.get("description", "") for c in pt.get("root_cause_analysis", [])) or "Routine changes"
            lines.append(f"| {pt.get('period')} | `{pt.get('commit_hash', 'N/A')}` | {pt.get('risk_score')} | {pt.get('risk_delta')} | {causes} |")

        lines.extend([
            "",
            "## 4. Developer Knowledge Concentration & Ownership Risk",
            f"- **Concentration Score**: {ownership.get('overall_concentration_score', 0)}/100 ({ownership.get('concentration_level', 'LOW')})",
            f"- **Concentrated Critical Modules**: {len(ownership.get('critical_concentrated_modules', []))}",
            "",
            "| Module | Criticality | Top Contributor | Contributor Share | Knowledge Risk |",
            "| :--- | :--- | :--- | :--- | :--- |",
        ])

        for mod in ownership.get("modules", [])[:6]:
            lines.append(f"| `{mod.get('module_path')}` | {mod.get('criticality')} | {mod.get('top_contributor')} | {mod.get('top_contributor_share')}% | {mod.get('knowledge_concentration_risk')} |")

        lines.extend([
            "",
            "## 5. Risk Propagation & Potential Blast Radius",
            f"- **Total Dependency Nodes**: {len(graph_data.get('nodes', []))}",
            f"- **Total Relationship Edges**: {len(graph_data.get('edges', []))}",
            "",
            "### Top Potential Blast Radii",
        ])

        for br in graph_data.get("blast_radius_summary", [])[:4]:
            lines.append(f"- **Target File**: `{br.get('target_file')}` (Risk: {br.get('risk_score')})")
            lines.append(f"  - Directly affected files: {len(br.get('direct_affected', []))}")
            lines.append(f"  - Potentially affected descendants: {len(br.get('potentially_affected', []))}")
            lines.append(f"  - Scope Estimate: `{br.get('scope_estimate')}`")

        lines.extend([
            "",
            "## 6. Multi-Signal Fix-Priority Ranking",
            "| Rank | Priority | Target Component | Score | Recommended Developer Investigation |",
            "| :--- | :--- | :--- | :--- | :--- |",
        ])

        for item in fix_priorities[:8]:
            lines.append(f"| #{item.get('rank')} | **{item.get('priority')}** | `{item.get('target_path')}` | {item.get('risk_score')} | {item.get('recommended_investigation')} |")

        lines.extend([
            "",
            "## 7. Repository Contract Consistency Findings",
            "| Type | Severity | Artifact A | Artifact B | Conflict Details |",
            "| :--- | :--- | :--- | :--- | :--- |",
        ])

        for finding in contracts.get("findings", [])[:6]:
            lines.append(f"| {finding.get('finding_type')} | `{finding.get('severity')}` | `{finding.get('artifact_a')}` | `{finding.get('artifact_b')}` | {finding.get('conflict')} |")

        lines.extend([
            "",
            "## 8. Methodology & Signal Fusion Validation",
            ablation.get("conclusion", ""),
            "",
            "## 9. Limitations & Ethical Boundary",
            "- Predictions are probabilistic estimates derived from observed historical repository signals.",
            "- Findings recommend areas for human developer investigation; they do NOT evaluate individual developer performance.",
            "- In repositories with sparse commit history, confidence markers reflect data limitations rather than fabricated scores."
        ])

        return "\n".join(lines)
