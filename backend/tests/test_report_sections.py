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


def test_report_sections_handle_none_and_empty_inputs():
    fp = {"overall_score": 32.0, "overall_level": "MEDIUM", "dimensions": {}}
    contracts = {"total_findings": 0, "high_severity_count": 0, "findings": [], "coverage": None}
    ablation = {"is_experiment_valid": False, "leakage_audit": None, "conclusion": "Limited data"}

    exec_md = "\n".join(format_executive_section("o", "r", "https://github.com/o/r", "now", fp, contracts, []))
    contract_md = "\n".join(format_contract_section(contracts))
    ablation_md = "\n".join(format_ablation_section(ablation))

    assert "o/r" in exec_md
    assert "Contract Consistency" in contract_md
    assert "Under Audit" in ablation_md
    assert format_fingerprint_section(fp)
    assert format_timeline_section({"timeline": []})
    assert format_ownership_section({"modules": []})
    assert format_propagation_section({"blast_radius_summary": []})
    assert format_fix_priority_section([])
