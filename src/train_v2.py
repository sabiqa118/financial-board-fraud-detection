"""
Train model v2 (with customer-history features) and compare it with v1.

Run from the project root:
    python src/train_v2.py

Needs data/fraudTrain.csv and data/fraudTest.csv (Kaggle).
Writes to models/v2/ and does NOT touch the v1 model used by Streamlit.
"""

from pathlib import Path
from datetime import date
import json

import joblib
import numpy as np
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.metrics import (
    average_precision_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    f1_score,
)
from xgboost import XGBClassifier

from features import (
    build_features,
    BASE_NUM_COLS,
    HISTORY_NUM_COLS,
    CAT_COLS,
    FEATURE_COLS_V1,
    FEATURE_COLS_V2,
)


# 1. Paths and settings
BASE_DIR = Path(__file__).resolve().parents[1]
TRAIN_PATH = BASE_DIR / "data" / "fraudTrain.csv"
TEST_PATH = BASE_DIR / "data" / "fraudTest.csv"
OUT_DIR = BASE_DIR / "models" / "v2"

TARGET = "is_fraud"
REVIEW_TARGET_RECALL = 0.95   # "review" tier must catch 95% of fraud on validation

RAW_COLS = [
    "trans_date_trans_time", "cc_num", "amt", "category", "gender",
    "dob", "lat", "long", "city_pop", "merch_lat", "merch_long", TARGET,
]


# 2. Model pipeline
def make_pipeline(num_cols, ratio):
    preprocessor = ColumnTransformer(
        [
            ("num", StandardScaler(), num_cols),
            ("cat", OneHotEncoder(handle_unknown="ignore"), CAT_COLS),
        ],
        sparse_threshold=0,   # always dense, so missing values stay NaN
    )
    model = XGBClassifier(
        n_estimators=300,
        max_depth=6,
        learning_rate=0.1,
        scale_pos_weight=ratio,
        n_jobs=-1,
        random_state=42,
        eval_metric="aucpr",
    )
    return Pipeline([("pre", preprocessor), ("model", model)])


def class_ratio(y):
    return (y == 0).sum() / (y == 1).sum()


# 3. Thresholds (chosen on validation data only)
def choose_thresholds(y_true, scores):
    precision, recall, thresholds = precision_recall_curve(y_true, scores)
    precision, recall = precision[:-1], recall[:-1]

    f1 = 2 * precision * recall / (precision + recall + 1e-9)
    block = float(thresholds[np.argmax(f1)])

    # Highest threshold that still reaches the target recall
    ok = np.where(recall >= REVIEW_TARGET_RECALL)[0]
    review = float(thresholds[ok.max()]) if len(ok) else float(thresholds[0])
    review = min(review, block)

    return {"block": block, "review": review}


def evaluate(y_true, scores, threshold):
    predictions = (scores >= threshold).astype(int)
    return {
        "precision": round(float(precision_score(y_true, predictions, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, predictions, zero_division=0)), 4),
        "f1": round(float(f1_score(y_true, predictions, zero_division=0)), 4),
        "flagged_share": round(float(predictions.mean()), 5),
    }


# 4. Train one feature set end to end
def run(name, feature_cols, num_cols, train, test):
    print(f"\n=== {name} ===")

    split = int(len(train) * 0.80)
    fit_data, val_data = train.iloc[:split], train.iloc[split:]

    # a) fit on the first 80% of time, choose thresholds on the last 20%
    val_model = make_pipeline(num_cols, class_ratio(fit_data[TARGET]))
    val_model.fit(fit_data[feature_cols], fit_data[TARGET])
    val_scores = val_model.predict_proba(val_data[feature_cols])[:, 1]
    thresholds = choose_thresholds(val_data[TARGET], val_scores)
    print(f"Thresholds (validation): block={thresholds['block']:.4f}  review={thresholds['review']:.4f}")

    # b) refit on all training data, evaluate ONCE on the test set
    final_model = make_pipeline(num_cols, class_ratio(train[TARGET]))
    final_model.fit(train[feature_cols], train[TARGET])
    test_scores = final_model.predict_proba(test[feature_cols])[:, 1]

    metrics = {
        "pr_auc": round(float(average_precision_score(test[TARGET], test_scores)), 4),
        "block": evaluate(test[TARGET], test_scores, thresholds["block"]),
        "review": evaluate(test[TARGET], test_scores, thresholds["review"]),
        "thresholds": {k: round(v, 6) for k, v in thresholds.items()},
    }
    print(json.dumps(metrics, indent=2))
    return final_model, thresholds, metrics, test_scores


# 5. Main
def main():
    print("Loading data...")
    train_raw = pd.read_csv(TRAIN_PATH, usecols=RAW_COLS)
    test_raw = pd.read_csv(TEST_PATH, usecols=RAW_COLS)
    train_raw["_split"] = "train"
    test_raw["_split"] = "test"

    # History features are computed over train + test together, so a test
    # transaction can see the same card's earlier (training-period) history.
    # They only ever use EARLIER rows, so nothing leaks from the future.
    print("Building features (takes a minute)...")
    data = build_features(pd.concat([train_raw, test_raw], ignore_index=True))

    train = (
        data[data["_split"] == "train"]
        .sort_values("trans_date_trans_time", kind="mergesort")
        .reset_index(drop=True)
    )
    test = data[data["_split"] == "test"].reset_index(drop=True)
    print(f"Train: {len(train):,} rows  Test: {len(test):,} rows")

    _, _, metrics_v1, _ = run(
        "v1: transaction features only", FEATURE_COLS_V1, BASE_NUM_COLS, train, test
    )
    model_v2, thresholds_v2, metrics_v2, scores_v2 = run(
        "v2: + customer history", FEATURE_COLS_V2, BASE_NUM_COLS + HISTORY_NUM_COLS, train, test
    )

    # Feature importance for v2 (gain), grouped back to original columns
    pre = model_v2.named_steps["pre"]
    booster = model_v2.named_steps["model"].get_booster()
    names = pre.get_feature_names_out()
    gain = booster.get_score(importance_type="gain")
    importance = {}
    for i, full_name in enumerate(names):
        column = full_name.split("__", 1)[1]
        for cat in CAT_COLS:
            if column.startswith(cat + "_"):
                column = cat
        importance[column] = importance.get(column, 0.0) + gain.get(f"f{i}", 0.0)
    total = sum(importance.values()) or 1.0
    importance = dict(sorted(
        ((k, round(v / total, 4)) for k, v in importance.items()),
        key=lambda item: -item[1],
    ))

    # PR curve points for the frontend evaluation page (thinned out)
    precision, recall, _ = precision_recall_curve(test[TARGET], scores_v2)
    keep = np.unique(np.linspace(0, len(precision) - 1, 200).astype(int))
    pr_curve = {
        "precision": [round(float(p), 4) for p in precision[keep]],
        "recall": [round(float(r), 4) for r in recall[keep]],
    }

    # Save
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    version = f"xgb-history-{date.today().isoformat()}"

    joblib.dump(model_v2, OUT_DIR / "model.joblib")
    (OUT_DIR / "thresholds.json").write_text(json.dumps({
        "model_version": version,
        "block": thresholds_v2["block"],
        "review": thresholds_v2["review"],
        "review_target_recall": REVIEW_TARGET_RECALL,
    }, indent=4))
    (OUT_DIR / "metrics.json").write_text(json.dumps({
        "model_version": version,
        "v1": metrics_v1,
        "v2": metrics_v2,
        "feature_importance_v2": importance,
    }, indent=4))
    (OUT_DIR / "pr_curve.json").write_text(json.dumps(pr_curve))

    print("\nSUMMARY (test set)")
    print(f"  PR-AUC v1: {metrics_v1['pr_auc']:.3f}")
    print(f"  PR-AUC v2: {metrics_v2['pr_auc']:.3f}")
    print(f"\nSaved to {OUT_DIR}")


if __name__ == "__main__":
    main()