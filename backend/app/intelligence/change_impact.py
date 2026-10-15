from collections import defaultdict
from pathlib import Path
from app.static_analysis.language_detector import LanguageDetector

class ChangeImpactEngine:
    """
    Estimates the risk and blast radius of modifying a specific target file.
    Distinct from Feature 5 (Propagation Graph): Feature 1 evaluates change-modification hazard,
    regression likelihood, and immediate co-change coupling for a specific proposed edit.
    """

    @staticmethod
    def predict_impact(
        target_file: str,
        file_churn: dict,
        co_changes: dict,
        ast_data: dict,
        test_info: dict,
        has_sufficient_history: bool
    ) -> dict:
        clean_target = target_file.replace("\\", "/").strip()
        churn_info = file_churn.get(clean_target, {"commits": 0, "added": 0, "deleted": 0, "defect_fixes": 0})
        file_ast = ast_data.get(clean_target, {})
        commit_count = churn_info.get("commits", 0)
        defect_fixes = churn_info.get("defect_fixes", 0)
        complexity = file_ast.get("cyclomatic_complexity", 1)

        # Insufficient data check (P0.1 & Scope Rule 1)
        if not has_sufficient_history or commit_count < 2:
            return {
                "target_file": clean_target,
                "risk_score": 18.0,
                "risk_level": "LOW",
                "confidence": "INSUFFICIENT_EVIDENCE",
                "predicted_affected_files": [],
                "predicted_affected_modules": [],
                "estimated_change_scope": "ISOLATED",
                "historical_evidence": {
                    "commits_modifying_file": commit_count,
                    "historical_defect_fixes": defect_fixes,
                    "note": "Insufficient historical commit data (< 2 commits on file) for confident impact prediction."
                },
                "contributing_factors": ["Sparse commit history for this component"],
                "explanation": "Prediction confidence is low due to insufficient historical change data. No cascading impact substantiated."
            }

        # 1. Historical co-change coupling (only source code files, P0.2)
        couplings = []
        for f1, targets in co_changes.items():
            if f1 == clean_target:
                for f2, cnt in targets.items():
                    if LanguageDetector.is_source_code(f2):
                        couplings.append((f2, cnt))
            elif clean_target in targets and LanguageDetector.is_source_code(f1):
                couplings.append((f1, targets[clean_target]))

        couplings.sort(key=lambda x: x[1], reverse=True)
        top_coupled_files = [f for f, cnt in couplings[:6]]
        top_coupled_modules = list(set(Path(f).parent.as_posix() for f in top_coupled_files if Path(f).parent.as_posix() != "."))

        # 2. Structural dependents importing this module
        structural_dependents = []
        target_stem = Path(clean_target).stem
        for other_file, o_ast in ast_data.items():
            if other_file != clean_target and LanguageDetector.is_source_code(other_file):
                if any(target_stem in imp for imp in o_ast.get("imports", [])):
                    structural_dependents.append(other_file)

        # Merge affected files without duplication
        affected_set = list(dict.fromkeys(top_coupled_files + structural_dependents[:4]))

        # Scope classification strictly tied to affected count
        if len(affected_set) == 0:
            scope = "ISOLATED"
        elif len(affected_set) <= 2:
            scope = "LOCAL"
        elif len(affected_set) <= 5:
            scope = "MODERATE"
        else:
            scope = "EXTENSIVE"

        # 3. Calibrated Risk Score for this specific change (P0.1)
        # Churn factor: (0 - 25 pts)
        s_churn = min(25.0, (commit_count / 15.0) * 20.0)
        # Defect patch frequency: (0 - 30 pts)
        s_defect = min(30.0, defect_fixes * 8.0)
        # Structural complexity: (0 - 20 pts)
        s_complexity = min(20.0, (complexity / 20.0) * 20.0)
        # Test protection gap: (0 - 15 pts)
        test_files = test_info.get("test_files", [])
        is_protected = any(Path(clean_target).stem.lower() in t.lower() for t in test_files)
        s_test_penalty = 0.0 if is_protected else 15.0
        # Coupling cascade: (0 - 10 pts)
        s_cascade = min(10.0, len(affected_set) * 2.0)

        total_risk = round(min(100.0, s_churn + s_defect + s_complexity + s_test_penalty + s_cascade), 1)

        if total_risk >= 75.0:
            level = "CRITICAL"
        elif total_risk >= 50.0:
            level = "HIGH"
        elif total_risk >= 25.0:
            level = "MEDIUM"
        else:
            level = "LOW"

        factors = []
        if s_churn > 12:
            factors.append(f"High modification frequency ({commit_count} commits modifying this component)")
        if defect_fixes > 0:
            factors.append(f"Associated with {defect_fixes} historical defect/bug fix commits")
        if complexity > 15:
            factors.append(f"Elevated cyclomatic complexity ({complexity})")
        if not is_protected:
            factors.append("Low direct unit test protection identified")
        if affected_set:
            factors.append(f"Coupled with {len(affected_set)} downstream components")

        explanation = (
            f"Modifying '{clean_target}' exhibits {level} risk ({total_risk}/100) with {scope.lower()} change scope. "
            f"Evidence indicates {len(affected_set)} potentially affected components requiring regression testing."
        )

        return {
            "target_file": clean_target,
            "risk_score": total_risk,
            "risk_level": level,
            "confidence": "HIGH" if commit_count >= 8 else "MEDIUM",
            "predicted_affected_files": affected_set,
            "predicted_affected_modules": top_coupled_modules,
            "estimated_change_scope": scope,
            "historical_evidence": {
                "total_commits": commit_count,
                "lines_added": churn_info.get("added", 0),
                "lines_deleted": churn_info.get("deleted", 0),
                "defect_fixes": defect_fixes,
                "cyclomatic_complexity": complexity,
                "co_change_partners": len(couplings),
                "structural_dependents": len(structural_dependents),
                "test_protected": is_protected
            },
            "contributing_factors": factors if factors else ["Standard low-complexity change scope"],
            "explanation": explanation
        }
