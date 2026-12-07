from app.intelligence.fingerprint_dimensions import (
    risk_level,
    score_defect_dimension,
    score_dependency_dimension,
    score_socio_technical_dimension,
    score_structural_dimension,
    score_technical_debt_dimension,
    score_test_dimension,
    score_volatility_dimension,
)
from app.static_analysis.language_detector import LanguageDetector


class RiskFingerprintEngine:
    """
    Builds a calibrated, multidimensional repository risk fingerprint across 7 orthogonal dimensions.
    Scores use normalized density, sublinear saturation, and ratio metrics to avoid artificial 100/100 saturation.
    """

    DIMENSION_WEIGHTS = {
        "Structural Risk": 0.18,
        "Defect Risk": 0.20,
        "Technical Debt Risk": 0.14,
        "Test Risk": 0.20,
        "Change Volatility": 0.12,
        "Dependency Risk": 0.08,
        "Socio-Technical Risk": 0.08,
    }

    @staticmethod
    def _level(score: float) -> str:
        return risk_level(score)

    @classmethod
    def generate_fingerprint(
        cls,
        files_list: list[dict],
        ast_data: dict,
        git_data: dict,
        dep_data: dict,
        test_data: dict,
        ownership_data: dict,
    ) -> dict:
        has_history = git_data.get("has_sufficient_history", False)
        source_files = [
            f for f in files_list if f.get("is_source_code", LanguageDetector.is_source_code(f["path"]))
        ]
        total_source_files = max(len(source_files), 1)
        source_loc_safe = max(sum(f.get("loc", 0) for f in source_files), 100)
        source_ast = {f["path"]: ast_data.get(f["path"], {}) for f in source_files if f["path"] in ast_data}

        all_dims = {
            "structural": score_structural_dimension(source_files, source_ast, source_loc_safe),
            "defect": score_defect_dimension(git_data, test_data, source_loc_safe),
            "technical_debt": score_technical_debt_dimension(source_files, source_ast),
            "test": score_test_dimension(test_data, total_source_files),
            "change_volatility": score_volatility_dimension(git_data, total_source_files, source_loc_safe),
            "dependency": score_dependency_dimension(dep_data),
            "socio_technical": score_socio_technical_dimension(ownership_data),
        }

        overall_score = round(
            sum(d["score"] * cls.DIMENSION_WEIGHTS[d["name"]] for d in all_dims.values()), 1
        )
        confidence = (
            "HIGH"
            if has_history and len(source_files) > 10
            else ("MEDIUM" if len(source_files) > 3 else "INSUFFICIENT_EVIDENCE")
        )
        highest_dim = max(all_dims.values(), key=lambda x: x["score"])
        summary = (
            f"Repository Risk Fingerprint is {risk_level(overall_score)} ({overall_score}/100) with {confidence} confidence. "
            f"Primary risk driver is {highest_dim['name']} ({highest_dim['score']}/100)."
        )

        return {
            "overall_score": overall_score,
            "overall_level": risk_level(overall_score),
            "confidence": confidence,
            "dimensions": all_dims,
            "weights": dict(cls.DIMENSION_WEIGHTS),
            "summary": summary,
        }
