from app.reporting.report_generator import ReportGenerator


def test_report_generator_renders_all_nine_sections():
    md = ReportGenerator.generate_markdown(
        repo_data={"name": "demo", "owner": "acme", "url": "https://github.com/acme/demo"},
        fingerprint={
            "overall_score": 25.0,
            "overall_level": "MEDIUM",
            "confidence": "HIGH",
            "summary": "Balanced codebase.",
            "dimensions": {
                "structural": {
                    "name": "Structural Risk",
                    "score": 20.0,
                    "level": "LOW",
                    "evidence": ["Good | clean"],
                    "metrics": {"formula": "density | ratio"},
                    "responsible_components": ["app/main.py"],
                }
            },
        },
        timeline={
            "overall_trend": "STABLE",
            "trajectory_summary": "Stable",
            "timeline": [
                {"period": "2026-11", "commit_hash": "12345678", "risk_score": 20.0, "risk_delta": 0.0, "shift_explanation": "Baseline"}
            ],
        },
        ownership={"overall_concentration_score": 30.0, "socio_technical_risk_score": 25.0, "modules": [], "critical_concentrated_modules": []},
        graph_data={"blast_radius_summary": []},
        fix_priorities=[
            {"rank": 1, "priority": "LOW", "target_path": "app/main.py", "risk_score": 25.0, "recommended_investigation": "Monitor"}
        ],
        contracts={"total_findings": 0, "high_severity_count": 0, "findings": [], "coverage": {"assessment": "PARTIAL", "contracts_checked": 1, "checks_passed": 1, "checks_failed": 0, "artifacts_examined": ["README.md"], "artifacts_examined_count": 1}},
        ablation={"is_experiment_valid": False, "leakage_audit": {"audit_passed": True}, "conclusion": "Withheld"},
    )

    assert "# Repository Intelligence Report: acme/demo" in md
    assert "## 1. Executive Summary" in md
    assert "## 9. Methodological Limitations & Boundaries" in md
    assert "Good / clean" in md
