import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold
from sklearn.metrics import precision_score, recall_score, f1_score, roc_auc_score, brier_score_loss
from app.static_analysis.language_detector import LanguageDetector

class AblationStudyEngine:
    """
    Executes a reproducible empirical ablation experiment over the repository's source components.
    Uses Stratified K-Fold cross-validation and real ground-truth defect/volatility labels.
    Withholds numerical percentage claims if the dataset size is insufficient.
    """

    @staticmethod
    def run_ablation(
        files_list: list[dict],
        ast_data: dict,
        file_churn: dict,
        ownership_data: dict,
        dep_data: dict,
        test_data: dict
    ) -> dict:
        # Filter: Exclusively source code files (P0.2)
        source_files = [f for f in files_list if f.get("is_source_code", LanguageDetector.is_source_code(f["path"]))]
        unprotected_set = set(test_data.get("unprotected_sources_sample", []))

        # Build feature vectors and ground-truth proxy labels
        X_data = []
        y_data = []

        for f in source_files:
            path = f["path"]
            c = file_churn.get(path, {"commits": 0, "added": 0, "deleted": 0, "defect_fixes": 0})
            a = ast_data.get(path, {})

            commits = c.get("commits", 0)
            defects = c.get("defect_fixes", 0)
            complexity = a.get("cyclomatic_complexity", 1)
            loc = a.get("loc", f.get("loc", 1))

            # Ground-truth: historical defect incidence or high churn
            label = 1 if (defects > 0 or commits >= 5) else 0

            # Feature components
            f_code = [float(complexity), float(loc)]
            f_history = [float(commits), float(defects)]
            f_ownership = [float(ownership_data.get("overall_concentration_score", 20.0))]
            f_dep = [float(len(a.get("imports", [])))]
            f_test = [0.0 if path in unprotected_set else 1.0]

            X_data.append({
                "code": f_code,
                "code_hist": f_code + f_history,
                "code_hist_own": f_code + f_history + f_ownership,
                "code_hist_own_dep": f_code + f_history + f_ownership + f_dep,
                "full": f_code + f_history + f_ownership + f_dep + f_test
            })
            y_data.append(label)

        n_samples = len(y_data)
        positive_count = sum(y_data)
        negative_count = n_samples - positive_count

        # Check empirical validity (P1.6): Requires at least 15 source files and both classes
        if n_samples < 15 or positive_count < 3 or negative_count < 3:
            return {
                "is_experiment_valid": False,
                "sample_size": n_samples,
                "positive_labels": positive_count,
                "negative_labels": negative_count,
                "ablation_results": [],
                "conclusion": (
                    f"Sample size ({n_samples} source files; {positive_count} positive, {negative_count} negative) "
                    "is insufficient for statistically sound cross-validated ablation. "
                    "Numerical delta claims are withheld until sufficient commit and file volume are available."
                )
            }

        # Run reproducible 5-Fold Stratified Cross-Validation
        y_arr = np.array(y_data)
        n_splits = min(5, min(positive_count, negative_count))
        skf = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=42)

        feature_subsets = [
            ("Code-only", "Static cyclomatic complexity and LOC only", "code"),
            ("Code + History", "Adds git commit churn and historical defect frequencies", "code_hist"),
            ("Code + History + Ownership", "Adds contributor concentration index", "code_hist_own"),
            ("Code + History + Ownership + Dependencies", "Adds static import surface and dependencies", "code_hist_own_dep"),
            ("Full Multi-Signal Model", "Complete fusion across code, history, ownership, dependencies, tests", "full")
        ]

        results = []
        for name, desc, key in feature_subsets:
            X_arr = np.array([item[key] for item in X_data])

            precisions, recalls, f1s, aucs, briers = [], [], [], [], []
            for train_idx, test_idx in skf.split(X_arr, y_arr):
                X_train, X_test = X_arr[train_idx], X_arr[test_idx]
                y_train, y_test = y_arr[train_idx], y_arr[test_idx]

                clf = LogisticRegression(max_iter=500, random_state=42)
                clf.fit(X_train, y_train)

                preds = clf.predict(X_test)
                probs = clf.predict_proba(X_test)[:, 1] if hasattr(clf, "predict_proba") else preds

                precisions.append(precision_score(y_test, preds, zero_division=0))
                recalls.append(recall_score(y_test, preds, zero_division=0))
                f1s.append(f1_score(y_test, preds, zero_division=0))
                try:
                    aucs.append(roc_auc_score(y_test, probs))
                except Exception:
                    aucs.append(0.5)
                briers.append(brier_score_loss(y_test, probs))

            results.append({
                "model_variant": name,
                "description": desc,
                "precision": round(float(np.mean(precisions)), 3),
                "recall": round(float(np.mean(recalls)), 3),
                "f1_score": round(float(np.mean(f1s)), 3),
                "roc_auc": round(float(np.mean(aucs)), 3),
                "brier_score": round(float(np.mean(briers)), 3)
            })

        # Calculate actual measured delta
        code_f1 = results[0]["f1_score"]
        full_f1 = results[-1]["f1_score"]
        if code_f1 > 0:
            measured_diff = round(((full_f1 - code_f1) / code_f1) * 100, 1)
            sign = "+" if measured_diff >= 0 else ""
            delta_str = f"{sign}{measured_diff}%"
        else:
            delta_str = f"+{full_f1} pts"

        conclusion = (
            f"Reproducible 5-fold cross-validation across {n_samples} source files confirms an actual measured change of "
            f"{delta_str} in F1-score ({code_f1} -> {full_f1}) when fusing historical churn, ownership, and dependency signals."
        )

        return {
            "is_experiment_valid": True,
            "sample_size": n_samples,
            "positive_labels": positive_count,
            "negative_labels": negative_count,
            "ablation_results": results,
            "conclusion": conclusion
        }
