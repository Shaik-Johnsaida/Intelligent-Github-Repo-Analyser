from collections import defaultdict
from pathlib import Path
import numpy as np

class ChangeImpactEngine:
    """Predicts risk score and blast radius of modifying a target file using co-change and AST evidence."""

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

        if not has_sufficient_history or churn_info["commits"] == 0:
            return {
                "target_file": clean_target,
                "risk_score": 25.0,
                "risk_level": "LOW",
                "confidence": "INSUFFICIENT_EVIDENCE",
                "predicted_affected_files": [],
                "predicted_affected_modules": [],
                "estimated_change_scope": "ISOLATED",
                "historical_evidence": {
                    "commits_modifying_file": churn_info["commits"],
                    "historical_defect_fixes": churn_info["defect_fixes"],
                    "note": "Insufficient historical commit data for confident prediction."
                },
                "contributing_factors": ["Sparse commit history for this file"],
                "explanation": "Prediction confidence is low due to insufficient historical change data. Insufficient evidence."
            }

        # 1. Co-change couplings
        couplings = []
        for f1, targets in co_changes.items():
            if f1 == clean_target:
                for f2, cnt in targets.items():
                    couplings.append((f2, cnt))
            elif clean_target in targets:
                couplings.append((f1, targets[clean_target]))

        couplings.sort(key=lambda x: x[1], reverse=True)
        top_coupled_files = [f for f, cnt in couplings[:8]]
        top_coupled_modules = list(set(Path(f).parent.as_posix() for f in top_coupled_files if Path(f).parent.as_posix() != "."))

        # 2. Structural imports coupling
        structural_dependents = []
        for other_file, o_ast in ast_data.items():
            if other_file != clean_target:
                target_stem = Path(clean_target).stem
                if any(target_stem in imp for imp in o_ast.get("imports", [])):
                    structural_dependents.append(other_file)

        # Merge predicted affected files (deduplicated)
        affected_set = set(top_coupled_files + structural_dependents[:5])
        predicted_affected = list(affected_set)[:10]

        # 3. Calculate Risk Score via Multi-Signal Fusion
        # Signal A: Churn frequency (0-30 pts)
        commit_count = churn_info["commits"]
        churn_score = min(30.0, commit_count * 2.5)

        # Signal B: Defect fix history (0-30 pts)
        defect_fixes = churn_info["defect_fixes"]
        defect_score = min(30.0, defect_fixes * 10.0)

        # Signal C: Coupling & blast radius (0-25 pts)
        coupling_score = min(25.0, len(couplings) * 3.0 + len(structural_dependents) * 2.5)

        # Signal D: Test protection gap (0-15 pts)
        is_protected = any(clean_target in t for t in test_info.get("test_files", []))
        test_penalty = 15.0 if not is_protected else 2.0

        total_risk = round(min(100.0, churn_score + defect_score + coupling_score + test_penalty), 1)

        # Risk level
        if total_risk >= 75.0:
            level = "CRITICAL"
            scope = "EXTENSIVE"
        elif total_risk >= 50.0:
            level = "HIGH"
            scope = "MODERATE"
        elif total_risk >= 25.0:
            level = "MEDIUM"
            scope = "LOCAL"
        else:
            level = "LOW"
            scope = "ISOLATED"

        factors = []
        if churn_score > 15:
            factors.append(f"High historical churn ({commit_count} commits modifying this file)")
        if defect_fixes > 0:
            factors.append(f"Associated with {defect_fixes} previous defect/fix commits")
        if couplings:
            factors.append(f"Strong historical co-change coupling with {len(couplings)} files")
        if structural_dependents:
            factors.append(f"{len(structural_dependents)} structural dependents directly import this module")
        if not is_protected:
            factors.append("Low direct test protection identified")

        explanation = (
            f"Modifying '{clean_target}' exhibits {level} risk ({total_risk}/100). "
            f"Evidence indicates {len(predicted_affected)} potentially affected files with {scope.lower()} blast radius."
        )

        return {
            "target_file": clean_target,
            "risk_score": total_risk,
            "risk_level": level,
            "confidence": "HIGH" if commit_count >= 10 else "MEDIUM",
            "predicted_affected_files": predicted_affected,
            "predicted_affected_modules": top_coupled_modules,
            "estimated_change_scope": scope,
            "historical_evidence": {
                "total_commits": commit_count,
                "lines_added": churn_info["added"],
                "lines_deleted": churn_info["deleted"],
                "defect_fixes": defect_fixes,
                "co_change_partners": len(couplings),
                "structural_dependents": len(structural_dependents)
            },
            "contributing_factors": factors,
            "explanation": explanation
        }
