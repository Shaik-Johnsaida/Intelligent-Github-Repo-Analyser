from collections import defaultdict

class RiskFingerprintEngine:
    """Builds a multidimensional repository risk fingerprint across 7 core dimensions."""

    @staticmethod
    def _level(score: float) -> str:
        if score >= 75:
            return "CRITICAL"
        if score >= 50:
            return "HIGH"
        if score >= 25:
            return "MEDIUM"
        return "LOW"

    @classmethod
    def generate_fingerprint(
        cls,
        files_list: list[dict],
        ast_data: dict,
        git_data: dict,
        dep_data: dict,
        test_data: dict,
        ownership_data: dict
    ) -> dict:
        has_history = git_data.get("has_sufficient_history", False)
        file_churn = git_data.get("file_churn", {})

        # 1. Structural Risk
        high_complex_files = [
            f for f, data in ast_data.items()
            if data.get("cyclomatic_complexity", 0) > 15
        ]
        avg_complexity = (
            sum(d.get("cyclomatic_complexity", 1) for d in ast_data.values()) / max(len(ast_data), 1)
        )
        struct_score = min(100.0, round((avg_complexity * 3.5) + (len(high_complex_files) * 6.0), 1))
        struct_dim = {
            "name": "Structural Risk",
            "score": struct_score,
            "level": cls._level(struct_score),
            "evidence": [
                f"Average cyclomatic complexity is {round(avg_complexity, 1)} across modules.",
                f"{len(high_complex_files)} files exceed cyclomatic complexity threshold of 15."
            ],
            "contributing_factors": ["High branching density", "Deep class/function hierarchy"] if high_complex_files else ["Clean structural layout"],
            "responsible_components": high_complex_files[:5],
            "metrics": {"avg_complexity": round(avg_complexity, 1), "high_complexity_count": len(high_complex_files)}
        }

        # 2. Defect Risk
        defect_fixes_total = sum(c["defect_fixes"] for c in file_churn.values())
        defect_files = [f for f, c in file_churn.items() if c["defect_fixes"] > 0]
        defect_score = min(100.0, round(defect_fixes_total * 7.5, 1)) if has_history else 20.0
        defect_dim = {
            "name": "Defect Risk",
            "score": defect_score,
            "level": cls._level(defect_score),
            "evidence": [
                f"{defect_fixes_total} commits explicitly addressed defects/bugs in history.",
                f"{len(defect_files)} files required historical defect patches."
            ] if has_history else ["Insufficient commit history to measure defect occurrence accurately."],
            "contributing_factors": ["Frequent bug fix iterations", "Recurring hotspots"] if defect_files else ["Low historical defect density"],
            "responsible_components": defect_files[:5],
            "metrics": {"total_defect_commits": defect_fixes_total, "affected_files_count": len(defect_files)}
        }

        # 3. Technical Debt Risk
        debt_scores = [d.get("technical_debt_score", 0) for d in ast_data.values()]
        avg_debt = sum(debt_scores) / max(len(debt_scores), 1)
        high_debt_files = [f for f, d in ast_data.items() if d.get("technical_debt_score", 0) > 40]
        debt_score = min(100.0, round(avg_debt * 1.8 + len(high_debt_files) * 4.0, 1))
        debt_dim = {
            "name": "Technical Debt Risk",
            "score": debt_score,
            "level": cls._level(debt_score),
            "evidence": [
                f"Average technical debt indicator is {round(avg_debt, 1)}/100.",
                f"{len(high_debt_files)} files show high complexity-to-LOC ratios."
            ],
            "contributing_factors": ["Token sprawl", "High maintenance density"],
            "responsible_components": high_debt_files[:5],
            "metrics": {"avg_debt_score": round(avg_debt, 1), "high_debt_files_count": len(high_debt_files)}
        }

        # 4. Test Risk
        test_score = test_data.get("test_risk_score", 50.0)
        test_dim = {
            "name": "Test Risk",
            "score": test_score,
            "level": test_data.get("test_level", "MEDIUM"),
            "evidence": [
                test_data.get("summary", "Test analysis completed."),
                f"Protection ratio is {test_data.get('protection_ratio', 0)}% across {test_data.get('total_source_files', 0)} source files."
            ],
            "contributing_factors": ["Missing automated suites" if not test_data.get("has_tests") else "Gaps in module test mapping"],
            "responsible_components": test_data.get("unprotected_sources_sample", [])[:5],
            "metrics": {"protection_ratio": test_data.get("protection_ratio", 0), "total_tests": test_data.get("total_test_files", 0)}
        }

        # 5. Change Volatility
        volatility_hotspots = [f for f, c in file_churn.items() if c["commits"] > 5]
        total_churn_loc = sum(c["added"] + c["deleted"] for c in file_churn.values())
        vol_score = min(100.0, round(len(volatility_hotspots) * 8.0 + (total_churn_loc / 1000.0), 1)) if has_history else 15.0
        vol_dim = {
            "name": "Change Volatility",
            "score": vol_score,
            "level": cls._level(vol_score),
            "evidence": [
                f"{len(volatility_hotspots)} files modified frequently across commit history.",
                f"Total historical churn volume is {total_churn_loc} lines."
            ] if has_history else ["Insufficient commit history to observe volatility trends."],
            "contributing_factors": ["High modification frequency in core modules"] if volatility_hotspots else ["Stable revision cadence"],
            "responsible_components": volatility_hotspots[:5],
            "metrics": {"hotspot_files": len(volatility_hotspots), "churn_lines": total_churn_loc}
        }

        # 6. Dependency Risk
        dep_score = dep_data.get("dependency_risk_score", 10.0)
        dep_dim = {
            "name": "Dependency Risk",
            "score": dep_score,
            "level": cls._level(dep_score),
            "evidence": [
                f"{dep_data.get('total_dependencies', 0)} third-party dependencies declared across {len(dep_data.get('manifests_found', []))} manifests."
            ],
            "contributing_factors": ["Broad third-party external surface"] if dep_score > 30 else ["Minimal external dependencies"],
            "responsible_components": list(dep_data.get("dependencies", {}).keys())[:5],
            "metrics": {"total_dependencies": dep_data.get("total_dependencies", 0)}
        }

        # 7. Socio-Technical Risk
        socio_score = ownership_data.get("overall_concentration_score", 20.0)
        socio_dim = {
            "name": "Socio-Technical Risk",
            "score": socio_score,
            "level": ownership_data.get("concentration_level", "LOW"),
            "evidence": [
                f"Knowledge concentration score is {round(socio_score, 1)}/100.",
                f"{len(ownership_data.get('critical_concentrated_modules', []))} critical modules depend heavily on single contributors."
            ],
            "contributing_factors": ["Knowledge siloed in key contributors"] if socio_score > 50 else ["Well-distributed contribution share"],
            "responsible_components": ownership_data.get("critical_concentrated_modules", [])[:5],
            "metrics": {"concentration_score": socio_score}
        }

        # Synthesize Overall Score (weighted multi-signal fusion)
        weights = {
            "Structural Risk": 0.18,
            "Defect Risk": 0.20,
            "Technical Debt Risk": 0.14,
            "Test Risk": 0.20,
            "Change Volatility": 0.12,
            "Dependency Risk": 0.08,
            "Socio-Technical Risk": 0.08
        }
        all_dims = {
            "structural": struct_dim,
            "defect": defect_dim,
            "technical_debt": debt_dim,
            "test": test_dim,
            "change_volatility": vol_dim,
            "dependency": dep_dim,
            "socio_technical": socio_dim
        }

        overall_score = round(sum(d["score"] * weights[d["name"]] for d in all_dims.values()), 1)
        confidence = "HIGH" if has_history and len(files_list) > 10 else ("MEDIUM" if len(files_list) > 3 else "INSUFFICIENT_EVIDENCE")

        summary = (
            f"Repository Risk Fingerprint is {cls._level(overall_score)} ({overall_score}/100) with {confidence} confidence. "
            f"Primary risk drivers: {max(all_dims.values(), key=lambda x: x['score'])['name']}."
        )

        return {
            "overall_score": overall_score,
            "overall_level": cls._level(overall_score),
            "confidence": confidence,
            "dimensions": all_dims,
            "summary": summary
        }
