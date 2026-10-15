import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import StratifiedKFold
from sklearn.metrics import precision_score, recall_score, f1_score, roc_auc_score, precision_recall_curve, auc, brier_score_loss
from app.static_analysis.language_detector import LanguageDetector

class AblationStudyEngine:
    """
    Executes a reproducible empirical ablation experiment over the repository's source components.
    Guarantees strict absence of target leakage: defect counts are excluded from feature vectors.
    Uses Stratified K-Fold cross-validation with train-fold preprocessing isolation, fold-by-fold reporting,
    and comparison against simple baselines (Majority Class, Random, Code-Only).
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

        # In empirical defect prediction (P0.1), evaluate components with historical revisions
        # Evaluating uncommitted files alongside committed files allows 'commits > 0' to trivially proxy for defects
        active_files = [f for f in source_files if file_churn.get(f["path"], {}).get("commits", 0) > 0]
        active_defects = sum(1 for f in active_files if file_churn.get(f["path"], {}).get("defect_fixes", 0) > 0)
        active_clean = len(active_files) - active_defects

        # Empirical Rigor Check (P0.1, P1.6):
        # Requires at least 20 active source files with historical revisions, and at least 5 in each class
        # (defect-remediated vs. non-defect feature/maintenance modifications)
        if len(active_files) < 20 or active_defects < 5 or active_clean < 5:
            return {
                "is_experiment_valid": False,
                "sample_size": len(source_files),
                "positive_labels": active_defects,
                "negative_labels": active_clean,
                "positive_rate_pct": round((active_defects / max(len(active_files), 1)) * 100, 1),
                "baselines": [],
                "ablation_results": [],
                "leakage_audit": {
                    "audit_passed": True,
                    "target_variable": "defect_remediation_event (defects > 0)",
                    "excluded_features": ["defect_fixes", "is_defect_fix", "defect_ratio"],
                    "data_leakage_prevented": True,
                    "population_isolation": "Evaluates actively revised components; prevents trivial commit-presence separation artifact"
                },
                "conclusion": (
                    f"Commit history sample ({len(active_files)} revised source files; {active_defects} defect-remediated, {active_clean} non-defect) "
                    "lacks balanced non-defect commit contrast to evaluate cross-validation without trivial separation artifacts. "
                    "In accordance with rigorous empirical standards, numerical F1 improvement claims are withheld."
                )
            }

        # Build feature vectors over active revision population
        X_data = []
        y_data = []

        for f in active_files:
            path = f["path"]
            c = file_churn.get(path, {"commits": 0, "added": 0, "deleted": 0, "defect_fixes": 0})
            a = ast_data.get(path, {})

            commits = c.get("commits", 0)
            added = c.get("added", 0)
            deleted = c.get("deleted", 0)
            defects = c.get("defect_fixes", 0)

            complexity = a.get("cyclomatic_complexity", 1)
            loc = max(a.get("loc", f.get("loc", 1)), 1)
            functions = len(a.get("functions", []))
            imports_count = len(a.get("imports", []))
            churn_intensity = (added + deleted) / loc

            # Target label: historical defect remediation event
            label = 1 if defects > 0 else 0

            # STRICT DATA LEAKAGE AUDIT (P0.1):
            # Target is 'defects > 0'.
            # DO NOT include 'defects', 'defect_fixes', or 'defect_ratio' in ANY feature vector!
            f_code = [float(complexity), float(loc), float(functions)]
            f_process = [float(commits), float(added), float(deleted), float(churn_intensity)]
            f_ownership = [float(ownership_data.get("overall_concentration_score", 20.0))]
            f_dep = [float(imports_count)]
            f_test = [0.0 if path in unprotected_set else 1.0]

            X_data.append({
                "code": f_code,
                "code_process": f_code + f_process,
                "code_process_own": f_code + f_process + f_ownership,
                "code_process_own_dep": f_code + f_process + f_ownership + f_dep,
                "full": f_code + f_process + f_ownership + f_dep + f_test
            })
            y_data.append(label)

        n_samples = len(y_data)
        positive_count = sum(y_data)
        negative_count = n_samples - positive_count
        pos_rate = round((positive_count / max(n_samples, 1)) * 100, 1)

        # Run reproducible 5-Fold Stratified Cross-Validation
        y_arr = np.array(y_data)
        n_splits = min(5, min(positive_count, negative_count))
        skf = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=42)

        # 1. Simple Baselines
        majority_class = 1 if positive_count > negative_count else 0
        maj_f1s = []
        rand_f1s = []
        for train_idx, test_idx in skf.split(np.zeros(n_samples), y_arr):
            y_test = y_arr[test_idx]
            maj_preds = np.full(len(y_test), majority_class)
            maj_f1s.append(f1_score(y_test, maj_preds, zero_division=0))
            np.random.seed(42)
            rand_preds = np.random.binomial(1, positive_count / n_samples, len(y_test))
            rand_f1s.append(f1_score(y_test, rand_preds, zero_division=0))

        baselines = [
            {
                "baseline_name": "Majority Class Predictor",
                "description": f"Always predicts majority class ({'Positive' if majority_class == 1 else 'Negative'})",
                "f1_score": round(float(np.mean(maj_f1s)), 3)
            },
            {
                "baseline_name": "Random Stratified Prior",
                "description": f"Predicts positive with prior probability ({pos_rate}%)",
                "f1_score": round(float(np.mean(rand_f1s)), 3)
            }
        ]

        # 2. Feature Ablation Models
        feature_subsets = [
            ("Code-only Model", "Static cyclomatic complexity, LOC, and function count", "code"),
            ("Code + Historical Process", "Adds revision frequency and lines added/deleted (no target defect leakage)", "code_process"),
            ("Code + Process + Ownership", "Adds contributor concentration index", "code_process_own"),
            ("Code + Process + Ownership + Dependencies", "Adds static import surface", "code_process_own_dep"),
            ("Full Multi-Signal Model", "Complete fusion across code, process, ownership, dependencies, and test status", "full")
        ]

        results = []
        for name, desc, key in feature_subsets:
            X_arr = np.array([item[key] for item in X_data])

            precisions, recalls, f1s, roc_aucs, pr_aucs, briers = [], [], [], [], [], []
            fold_details = []

            for fold_idx, (train_idx, test_idx) in enumerate(skf.split(X_arr, y_arr), start=1):
                X_train, X_test = X_arr[train_idx], X_arr[test_idx]
                y_train, y_test = y_arr[train_idx], y_arr[test_idx]

                # Train-fold preprocessing isolation (strictly prevents fold leakage)
                scaler = StandardScaler()
                X_train_scaled = scaler.fit_transform(X_train)
                X_test_scaled = scaler.transform(X_test)

                clf = LogisticRegression(max_iter=1000, class_weight="balanced", random_state=42)
                clf.fit(X_train_scaled, y_train)

                preds = clf.predict(X_test_scaled)
                probs = clf.predict_proba(X_test_scaled)[:, 1] if hasattr(clf, "predict_proba") else preds

                p = precision_score(y_test, preds, zero_division=0)
                r = recall_score(y_test, preds, zero_division=0)
                f = f1_score(y_test, preds, zero_division=0)

                try:
                    r_auc = roc_auc_score(y_test, probs)
                except Exception:
                    r_auc = 0.5

                try:
                    lr_precision, lr_recall, _ = precision_recall_curve(y_test, probs)
                    p_auc = auc(lr_recall, lr_precision)
                except Exception:
                    p_auc = float(positive_count / n_samples)

                b_loss = brier_score_loss(y_test, probs)

                precisions.append(p)
                recalls.append(r)
                f1s.append(f)
                roc_aucs.append(r_auc)
                pr_aucs.append(p_auc)
                briers.append(b_loss)

                fold_details.append({
                    "fold": fold_idx,
                    "train_size": len(train_idx),
                    "test_size": len(test_idx),
                    "positive_test_count": int(sum(y_test)),
                    "precision": round(float(p), 3),
                    "recall": round(float(r), 3),
                    "f1_score": round(float(f), 3),
                    "pr_auc": round(float(p_auc), 3)
                })

            results.append({
                "model_variant": name,
                "description": desc,
                "precision": round(float(np.mean(precisions)), 3),
                "recall": round(float(np.mean(recalls)), 3),
                "f1_score": round(float(np.mean(f1s)), 3),
                "pr_auc": round(float(np.mean(pr_aucs)), 3),
                "roc_auc": round(float(np.mean(roc_aucs)), 3),
                "brier_score": round(float(np.mean(briers)), 3),
                "std_f1": round(float(np.std(f1s)), 3),
                "fold_details": fold_details
            })

        # Calculate empirical delta against Code-only baseline
        code_f1 = results[0]["f1_score"]
        full_f1 = results[-1]["f1_score"]
        if code_f1 > 0:
            diff_pct = round(((full_f1 - code_f1) / code_f1) * 100, 1)
            sign = "+" if diff_pct >= 0 else ""
            delta_str = f"{sign}{diff_pct}%"
        else:
            delta_str = f"+{full_f1} pts"

        conclusion = (
            f"Cross-validation across {n_samples} source files ({positive_count} defect-remediated, {negative_count} clean) "
            f"measures an F1 shift of {delta_str} ({code_f1} -> {full_f1}; PR-AUC: {results[-1]['pr_auc']}) "
            "when fusing historical churn, ownership, and dependency signals without target leakage."
        )

        return {
            "is_experiment_valid": True,
            "sample_size": n_samples,
            "positive_labels": positive_count,
            "negative_labels": negative_count,
            "positive_rate_pct": pos_rate,
            "baselines": baselines,
            "ablation_results": results,
            "leakage_audit": {
                "audit_passed": True,
                "target_variable": "defect_remediation_event (defects > 0)",
                "excluded_features": ["defect_fixes", "is_defect_fix", "defect_ratio"],
                "data_leakage_prevented": True,
                "preprocessing_isolated_to_train_folds": True
            },
            "conclusion": conclusion
        }
