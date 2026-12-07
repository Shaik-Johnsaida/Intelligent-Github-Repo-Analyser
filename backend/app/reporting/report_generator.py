from datetime import datetime, timezone
from app.reporting.report_sections import (
    format_ablation_section,
    format_contract_section,
    format_executive_section,
    format_fingerprint_section,
    format_fix_priority_section,
    format_ownership_section,
    format_propagation_section,
    format_timeline_section,
)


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
        ablation: dict,
    ) -> str:
        name = repo_data.get("name", "Repository")
        owner = repo_data.get("owner", "Owner")
        url = repo_data.get("url", "")
        gen_time = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

        lines: list[str] = []
        lines.extend(format_executive_section(owner, name, url, gen_time, fingerprint, contracts, fix_priorities))
        lines.extend(format_fingerprint_section(fingerprint))
        lines.extend(format_timeline_section(timeline))
        lines.extend(format_ownership_section(ownership))
        lines.extend(format_propagation_section(graph_data))
        lines.extend(format_fix_priority_section(fix_priorities))
        lines.extend(format_contract_section(contracts))
        lines.extend(format_ablation_section(ablation))
        return "\n".join(lines)
