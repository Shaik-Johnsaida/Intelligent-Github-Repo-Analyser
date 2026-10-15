import math
from collections import defaultdict
from app.static_analysis.language_detector import LanguageDetector

class RiskFingerprintEngine:
    """
    Builds a calibrated, multidimensional repository risk fingerprint across 7 orthogonal dimensions.
    Scores use normalized density, sublinear saturation, and ratio metrics to avoid artificial 100/100 saturation.
    """

    @staticmethod
    def _level(score: float) -> str:
        if score >= 75.0:
            return "CRITICAL"
        if score >= 50.0:
            return "HIGH"
        if score >= 25.0:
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

        # Filter: Only evaluate executable source files for code metrics (P0.2)
        source_files = [f for f in files_list if f.get("is_source_code", LanguageDetector.is_source_code(f["path"]))]
        total_source_files = max(len(source_files), 1)
        source_loc = sum(f.get("loc", 0) for f in source_files)
        source_loc_safe = max(source_loc, 100)

        # 1. Structural Risk: Complexity density and high-complexity file ratio
        source_ast = {f["path"]: ast_data.get(f["path"], {}) for f in source_files if f["path"] in ast_data}
        high_complex_files = [
            p for p, d in source_ast.items()
            if d.get("cyclomatic_complexity", 0) > 15
        ]
        total_cyclomatic = sum(d.get("cyclomatic_complexity", 1) for d in source_ast.values())
        avg_complexity = total_cyclomatic / max(len(source_ast), 1)
        complexity_density = (total_cyclomatic / source_loc_safe) * 100
        high_complex_ratio = len(high_complex_files) / total_source_files

        # Calibrated Formula: Density scaling (0-35 pts) + High-complexity ratio (0-45 pts)
        density_pts = min(35.0, (complexity_density / 25.0) * 35.0)
        ratio_pts = min(45.0, (high_complex_ratio / 0.35) * 45.0)
        struct_score = min(100.0, round(density_pts + ratio_pts, 1))
        struct_dim = {
            "name": "Structural Risk",
            "score": struct_score,
            "level": cls._level(struct_score),
            "evidence": [
                f"Complexity density is {round(complexity_density, 2)} per 100 source LOC.",
                f"{len(high_complex_files)} of {total_source_files} source files ({round(high_complex_ratio * 100, 1)}%) exceed cyclomatic threshold of 15.",
                f"Average source cyclomatic complexity is {round(avg_complexity, 1)}."
            ],
            "contributing_factors": ["High branching density in core modules"] if high_complex_files else ["Well-partitioned modular control flow"],
            "responsible_components": high_complex_files[:5],
            "metrics": {
                "formula": "round(min(35, (density/25)*35) + min(45, (ratio/0.35)*45), 1)",
                "complexity_density": round(complexity_density, 2),
                "high_complexity_ratio": round(high_complex_ratio, 3),
                "avg_complexity": round(avg_complexity, 1),
                "calibration_note": "Structural scores reflect maintainability friction and cognitive complexity; high LOC alone does not imply defect risk."
            }
        }

        # 2. Defect Risk: Ratio of defect-fixing commits, defect density per KLOC, and test protection
        total_commits = max(git_data.get("total_commits", 0), 1)
        defect_fixes_total = sum(c.get("defect_fixes", 0) for p, c in file_churn.items() if LanguageDetector.is_source_code(p))
        defect_source_files = [p for p, c in file_churn.items() if c.get("defect_fixes", 0) > 0 and LanguageDetector.is_source_code(p)]
        
        defect_commit_ratio = defect_fixes_total / total_commits
        defects_per_kloc = (defect_fixes_total / (source_loc_safe / 1000.0))
        protection_ratio = test_data.get("protection_ratio", 0.0)

        if has_history:
            # Calibrated Defect Risk: Separates active maintenance from defect-proneness
            # 20-30% bug-fix commits reflects healthy issue resolution cadence (0-30 pts)
            commit_ratio_pts = min(30.0, (defect_commit_ratio / 0.50) * 30.0)
            # Defect density per KLOC sublinear scale (0-35 pts)
            density_pts = min(35.0, (1.0 - math.exp(-defects_per_kloc / 8.0)) * 35.0)
            # Protection modifier: Missing test protection amplifies defect risk up to 25%
            test_exposure = 1.0 + (0.25 * (1.0 - (protection_ratio / 100.0)))
            defect_score = min(100.0, round((commit_ratio_pts + density_pts) * test_exposure, 1))

            defect_evidence = [
                f"{defect_fixes_total} commits explicitly addressed bugs or issues ({round(defect_commit_ratio * 100, 1)}% of commit history).",
                f"Historical defect patch density is {round(defects_per_kloc, 2)} fixes per 1,000 source LOC.",
                f"{len(defect_source_files)} source files required historical defect remediation.",
                f"Test protection modifier: {round(test_exposure, 2)}x based on {protection_ratio}% automated test coverage."
            ]
        else:
            defect_score = 15.0
            defect_evidence = ["Insufficient historical commit depth (< 5 commits) to reliably quantify defect risk."]

        defect_classification_summary = git_data.get("defect_classification_summary", {})
        defect_dim = {
            "name": "Defect Risk",
            "score": defect_score,
            "level": cls._level(defect_score),
            "evidence": defect_evidence,
            "contributing_factors": ["Recurring defect remediation hotspots"] if defect_source_files else ["Low historical defect incidence"],
            "responsible_components": defect_source_files[:5],
            "metrics": {
                "formula": "round((min(30, (ratio/0.50)*30) + (1-exp(-density/8))*35) * (1 + 0.25*(1-protection/100)), 1)",
                "defect_commit_ratio": round(defect_commit_ratio, 3),
                "defects_per_kloc": round(defects_per_kloc, 2),
                "classification_method": defect_classification_summary.get("method", "Word-boundary regex with issue tracker ticket linkage"),
                "verified_issue_fixes": defect_classification_summary.get("verified_issue_fixes_count", 0),
                "calibration_note": "A high percentage of bug-fixing commits reflects project maturity and active maintenance practices alongside defect risk."
            }
        }

        # 3. Technical Debt Risk: Ratio of high-debt source files and average debt score
        source_debt_scores = [d.get("technical_debt_score", 0) for p, d in source_ast.items()]
        avg_debt = sum(source_debt_scores) / max(len(source_debt_scores), 1)
        high_debt_files = [p for p, d in source_ast.items() if d.get("technical_debt_score", 0) > 40]
        high_debt_ratio = len(high_debt_files) / total_source_files

        debt_score = min(100.0, round((avg_debt * 0.6) + (high_debt_ratio * 40.0), 1))
        debt_dim = {
            "name": "Technical Debt Risk",
            "score": debt_score,
            "level": cls._level(debt_score),
            "evidence": [
                f"Mean technical debt index across source files is {round(avg_debt, 1)}/100.",
                f"{len(high_debt_files)} source files ({round(high_debt_ratio * 100, 1)}%) exhibit high complexity-density debt."
            ],
            "contributing_factors": ["Structural token density and maintenance overhead"] if high_debt_files else ["Low technical debt indicators"],
            "responsible_components": high_debt_files[:5],
            "metrics": {
                "formula": "round((avg_debt_index * 0.6) + (high_debt_files/total_source * 40), 1)",
                "avg_debt_index": round(avg_debt, 1),
                "high_debt_ratio": round(high_debt_ratio, 3)
            }
        }

        # 4. Test Risk: Inverted protection ratio
        protection_ratio = test_data.get("protection_ratio", 0.0)
        has_tests = test_data.get("has_tests", False)
        if not has_tests:
            test_score = 85.0
            test_evidence = ["No automated tests detected in repository."]
        else:
            test_score = max(5.0, round(100.0 - (protection_ratio * 0.95), 1))
            test_evidence = [
                f"Source test protection ratio is {protection_ratio}% across {test_data.get('total_source_files', total_source_files)} source components.",
                f"{test_data.get('total_test_files', 0)} test files mapped to source modules."
            ]

        test_dim = {
            "name": "Test Risk",
            "score": test_score,
            "level": cls._level(test_score),
            "evidence": test_evidence,
            "contributing_factors": ["Gaps in automated test protection"] if test_score > 40 else ["Comprehensive test harness detected"],
            "responsible_components": test_data.get("unprotected_sources_sample", [])[:5],
            "metrics": {
                "formula": "if has_tests then 100 - (protection_ratio * 0.95) else 85",
                "protection_ratio": protection_ratio
            }
        }

        # 5. Change Volatility: Churn rate relative to codebase size and hotspot ratio
        source_churn = {p: c for p, c in file_churn.items() if LanguageDetector.is_source_code(p)}
        volatility_hotspots = [p for p, c in source_churn.items() if c.get("commits", 0) > 5]
        total_churn_lines = sum(c.get("added", 0) + c.get("deleted", 0) for c in source_churn.values())
        churn_rate = total_churn_lines / source_loc_safe
        hotspot_ratio = len(volatility_hotspots) / total_source_files

        if has_history:
            vol_score = min(100.0, round(min(churn_rate * 8.0, 40.0) + (hotspot_ratio * 60.0), 1))
            vol_evidence = [
                f"{len(volatility_hotspots)} source files ({round(hotspot_ratio * 100, 1)}%) identified as high-frequency revision hotspots.",
                f"Historical source churn rate is {round(churn_rate, 2)} modified lines per current LOC."
            ]
        else:
            vol_score = 10.0
            vol_evidence = ["Insufficient commit history to observe longitudinal churn volatility."]

        vol_dim = {
            "name": "Change Volatility",
            "score": vol_score,
            "level": cls._level(vol_score),
            "evidence": vol_evidence,
            "contributing_factors": ["Core modules undergo frequent revisions"] if volatility_hotspots else ["Stable commit revision cadence"],
            "responsible_components": volatility_hotspots[:5],
            "metrics": {
                "formula": "min(100, min(churn_rate * 8, 40) + (hotspot_files/total_source * 60))",
                "churn_rate": round(churn_rate, 2),
                "hotspot_ratio": round(hotspot_ratio, 3)
            }
        }

        # 6. Dependency Risk: Calibrated sublinear saturation model (P0.1, P1.3)
        # Avoids 100/100 saturation: 50 deps -> 27, 114 deps -> 51, 200 deps -> 71
        total_deps = dep_data.get("total_dependencies", 0)
        dep_score = round(min(100.0, 100.0 * (1.0 - math.exp(-total_deps / 160.0))), 1)
        dep_dim = {
            "name": "Dependency Risk",
            "score": dep_score,
            "level": cls._level(dep_score),
            "evidence": [
                f"{total_deps} declared external dependencies across {len(dep_data.get('manifests_found', []))} manifests.",
                f"Sublinear external attack surface score calibrated at {dep_score}/100."
            ],
            "contributing_factors": ["Expansive external dependency surface"] if dep_score > 50 else ["Moderate/minimal third-party dependencies"],
            "responsible_components": list(dep_data.get("dependencies", {}).keys())[:5],
            "metrics": {
                "formula": "round(100 * (1 - exp(-total_dependencies / 160)), 1)",
                "total_dependencies": total_deps,
                "calibration_note": "Dependency counts represent third-party integration surface and supply-chain maintenance exposure; dependencies are not presumed inherently defective."
            }
        }

        # 7. Socio-Technical Risk: Explicit distinction between HHI concentration & Risk (P0.3)
        concentration_hhi = ownership_data.get("overall_concentration_score", 20.0)
        critical_concentrated = ownership_data.get("critical_concentrated_modules", [])
        total_modules = max(len(ownership_data.get("modules", [])), 1)
        crit_silo_ratio = len(critical_concentrated) / total_modules

        # Formula: HHI base (0-50 pts) + Critical modules bottleneck penalty (0-50 pts)
        socio_score = min(100.0, round((concentration_hhi * 0.5) + (crit_silo_ratio * 50.0), 1))
        socio_dim = {
            "name": "Socio-Technical Risk",
            "score": socio_score,
            "level": cls._level(socio_score),
            "evidence": [
                f"Ownership Concentration (HHI) is {round(concentration_hhi, 1)}/100.",
                f"{len(critical_concentrated)} of {total_modules} modules ({round(crit_silo_ratio * 100, 1)}%) are critical and single-contributor dominated."
            ],
            "contributing_factors": ["High-criticality modules bottlenecked on single authors"] if critical_concentrated else ["Healthy knowledge redundancy across modules"],
            "responsible_components": critical_concentrated[:5],
            "metrics": {
                "formula": "round((concentration_hhi * 0.5) + (critical_silos/total_modules * 50), 1)",
                "concentration_hhi": concentration_hhi,
                "critical_silo_ratio": round(crit_silo_ratio, 3)
            }
        }

        # Synthesize Overall Score (calibrated weighted multi-signal fusion)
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
        confidence = "HIGH" if has_history and len(source_files) > 10 else ("MEDIUM" if len(source_files) > 3 else "INSUFFICIENT_EVIDENCE")

        highest_dim = max(all_dims.values(), key=lambda x: x["score"])
        summary = (
            f"Repository Risk Fingerprint is {cls._level(overall_score)} ({overall_score}/100) with {confidence} confidence. "
            f"Primary risk driver is {highest_dim['name']} ({highest_dim['score']}/100)."
        )

        return {
            "overall_score": overall_score,
            "overall_level": cls._level(overall_score),
            "confidence": confidence,
            "dimensions": all_dims,
            "weights": weights,
            "summary": summary
        }
