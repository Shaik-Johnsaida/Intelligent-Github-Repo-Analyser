import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import auc, brier_score_loss, f1_score, precision_recall_curve, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import StratifiedKFold
from sklearn.preprocessing import StandardScaler


def build_ablation_dataset(
    active_files: list[dict],
    ast_data: dict,
    file_churn: dict,
    ownership_data: dict,
    unprotected_set: set[str],
) -> tuple[list[dict], list[int]]:
    """Builds leakage-free feature vectors and binary defect labels per active source file."""
    X_data: list[dict] = []
    y_data: list[int] = []
    ownership_val = float(ownership_data.get("overall_concentration_score", 20.0))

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

        f_code = [float(complexity), float(loc), float(functions)]
        f_process = [float(commits), float(added), float(deleted), float(churn_intensity)]
        f_ownership = [ownership_val]
        f_dep = [float(imports_count)]
        f_test = [0.0 if path in unprotected_set else 1.0]

        X_data.append({
            "code": f_code,
            "code_process": f_code + f_process,
            "code_process_own": f_code + f_process + f_ownership,
            "code_process_own_dep": f_code + f_process + f_ownership + f_dep,
            "full": f_code + f_process + f_ownership + f_dep + f_test,
        })
        y_data.append(1 if defects > 0 else 0)

    return X_data, y_data


def evaluate_baselines(skf: StratifiedKFold, y_arr: np.ndarray, positive_count: int, negative_count: int) -> list[dict]:
    n_samples = len(y_arr)
    pos_rate = round((positive_count / max(n_samples, 1)) * 100, 1)
    majority_class = 1 if positive_count > negative_count else 0
    maj_f1s = []
    rand_f1s = []

    for _, test_idx in skf.split(np.zeros(n_samples), y_arr):
        y_test = y_arr[test_idx]
        maj_preds = np.full(len(y_test), majority_class)
        maj_f1s.append(f1_score(y_test, maj_preds, zero_division=0))
        np.random.seed(42)
        rand_preds = np.random.binomial(1, positive_count / n_samples, len(y_test))
        rand_f1s.append(f1_score(y_test, rand_preds, zero_division=0))

    return [
        {
            "baseline_name": "Majority Class Predictor",
            "description": f"Always predicts majority class ({'Positive' if majority_class == 1 else 'Negative'})",
            "f1_score": round(float(np.mean(maj_f1s)), 3),
        },
        {
            "baseline_name": "Random Stratified Prior",
            "description": f"Predicts positive with prior probability ({pos_rate}%)",
            "f1_score": round(float(np.mean(rand_f1s)), 3),
        },
    ]


def evaluate_feature_subset(
    name: str,
    desc: str,
    key: str,
    X_data: list[dict],
    y_arr: np.ndarray,
    skf: StratifiedKFold,
    positive_count: int,
) -> dict:
    n_samples = len(y_arr)
    X_arr = np.array([item[key] for item in X_data])
    precisions, recalls, f1s, roc_aucs, pr_aucs, briers = [], [], [], [], [], []
    fold_details = []

    for fold_idx, (train_idx, test_idx) in enumerate(skf.split(X_arr, y_arr), start=1):
        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(X_arr[train_idx])
        X_test_scaled = scaler.transform(X_arr[test_idx])
        y_train, y_test = y_arr[train_idx], y_arr[test_idx]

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
            "pr_auc": round(float(p_auc), 3),
        })

    return {
        "model_variant": name,
        "description": desc,
        "precision": round(float(np.mean(precisions)), 3),
        "recall": round(float(np.mean(recalls)), 3),
        "f1_score": round(float(np.mean(f1s)), 3),
        "pr_auc": round(float(np.mean(pr_aucs)), 3),
        "roc_auc": round(float(np.mean(roc_aucs)), 3),
        "brier_score": round(float(np.mean(briers)), 3),
        "std_f1": round(float(np.std(f1s)), 3),
        "fold_details": fold_details,
    }
