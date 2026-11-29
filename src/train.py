
from pathlib import Path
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
    f1_score
)

from xgboost import XGBClassifier


# 1. Project paths
BASE_DIR = Path(__file__).resolve().parents[1]

TRAIN_PATH = BASE_DIR / "data" / "fraudTrain.csv"
TEST_PATH = BASE_DIR / "data" / "fraudTest.csv"

MODEL_DIR = BASE_DIR / "models"
MODEL_PATH = MODEL_DIR / "fraud_model.joblib"
THRESHOLD_PATH = MODEL_DIR / "threshold.json"
METRICS_PATH = MODEL_DIR / "metrics.json"   


# 2. Feature engineering
def haversine(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(
        np.radians, [lat1, lon1, lat2, lon2]
    )

    a = (
        np.sin((lat2 - lat1) / 2) ** 2
        + np.cos(lat1) * np.cos(lat2)
        * np.sin((lon2 - lon1) / 2) ** 2
    )

    return 6371 * 2 * np.arcsin(np.sqrt(a))


def prepare(path):
    df = pd.read_csv(path).drop(
        columns=["Unnamed: 0"], errors="ignore"
    )

    df["trans_date_trans_time"] = pd.to_datetime(
        df["trans_date_trans_time"]
    )
    df["dob"] = pd.to_datetime(df["dob"])

    df["hour"] = df["trans_date_trans_time"].dt.hour
    df["day_of_week"] = (
        df["trans_date_trans_time"].dt.dayofweek
    )
    df["age"] = (
        df["trans_date_trans_time"] - df["dob"]
    ).dt.days // 365

    df["distance_km"] = haversine(
        df["lat"], df["long"],
        df["merch_lat"], df["merch_long"]
    )

    return df


# 3. Features
NUM_COLS = [
    "amt", "hour", "day_of_week",
    "age", "city_pop", "distance_km"
]

CAT_COLS = ["category", "gender"]

FEATURE_COLS = NUM_COLS + CAT_COLS
TARGET = "is_fraud"


# 4. Pipeline
def make_pipeline(model):
    preprocessor = ColumnTransformer([
        ("num", StandardScaler(), NUM_COLS),
        (
            "cat",
            OneHotEncoder(handle_unknown="ignore"),
            CAT_COLS
        )
    ])

    return Pipeline([
        ("pre", preprocessor),
        ("model", model)
    ])


def make_xgb(ratio):
    return XGBClassifier(
        n_estimators=300,
        max_depth=6,
        learning_rate=0.1,
        scale_pos_weight=ratio,
        n_jobs=-1,
        random_state=42,
        eval_metric="aucpr"
    )


# 5. Find the best threshold using validation data
def find_best_threshold(y_true, probabilities):
    precision, recall, thresholds = precision_recall_curve(
        y_true, probabilities
    )

    f1_scores = (
        2 * precision[:-1] * recall[:-1]
        / (precision[:-1] + recall[:-1] + 1e-9)
    )

    best_index = np.argmax(f1_scores)

    return float(thresholds[best_index])


# 6. Main training process
def main():
    print("Loading datasets...")

    train = prepare(TRAIN_PATH)
    test = prepare(TEST_PATH)

    # Keep chronological order for validation
    train = train.sort_values(
        "trans_date_trans_time"
    ).reset_index(drop=True)

    split_index = int(len(train) * 0.80)

    fit_data = train.iloc[:split_index]
    validation_data = train.iloc[split_index:]

    X_fit = fit_data[FEATURE_COLS]
    y_fit = fit_data[TARGET]

    X_val = validation_data[FEATURE_COLS]
    y_val = validation_data[TARGET]

    X_test = test[FEATURE_COLS]
    y_test = test[TARGET]

    print("Training initial XGBoost model...")

    ratio = (y_fit == 0).sum() / (y_fit == 1).sum()

    validation_model = make_pipeline(make_xgb(ratio))
    validation_model.fit(X_fit, y_fit)

    # Select threshold using validation data
    val_probabilities = validation_model.predict_proba(
        X_val
    )[:, 1]

    best_threshold = find_best_threshold(
        y_val, val_probabilities
    )

    print(f"\nBest validation threshold: {best_threshold:.4f}")

    val_predictions = (
        val_probabilities >= best_threshold
    ).astype(int)

    print(
        f"Validation F1: "
        f"{f1_score(y_val, val_predictions):.3f}"
    )

    # Refit final model using all training data
    print("\nTraining final model on full training data...")

    full_ratio = (
        (train[TARGET] == 0).sum()
        / (train[TARGET] == 1).sum()
    )

    final_model = make_pipeline(make_xgb(full_ratio))

    final_model.fit(train[FEATURE_COLS], train[TARGET])

    # Final evaluation on untouched test data
    print("\nEvaluating on test data...")

    test_probabilities = final_model.predict_proba(
        X_test
    )[:, 1]

    test_predictions = (
        test_probabilities >= best_threshold
    ).astype(int)

    pr_auc = average_precision_score(
        y_test, test_probabilities
    )

    precision = precision_score(
        y_test, test_predictions, zero_division=0
    )

    recall = recall_score(
        y_test, test_predictions, zero_division=0
    )

    f1 = f1_score(
        y_test, test_predictions, zero_division=0
    )

    print("\nFINAL TEST RESULTS")
    print("-------------------------")
    print(f"PR-AUC:    {pr_auc:.3f}")
    print(f"Precision: {precision:.3f}")
    print(f"Recall:    {recall:.3f}")
    print(f"F1-score:  {f1:.3f}")
    print(f"Threshold: {best_threshold:.4f}")


    # Save model and threshold separately
    MODEL_DIR.mkdir(parents=True, exist_ok=True)

    metrics = {
            "pr_auc": round(float(pr_auc), 4),
            "precision": round(float(precision), 4),
            "recall": round(float(recall), 4),
            "f1": round(float(f1), 4),
            "threshold": round(best_threshold, 4)
        }

    joblib.dump(final_model, MODEL_PATH)

    with open(THRESHOLD_PATH, "w") as file:
        json.dump(
            {"threshold": best_threshold},
            file,
            indent=4
        )

    with open(METRICS_PATH, "w") as file:
        json.dump(metrics, file, indent=4)

    print(f"\nModel saved to: {MODEL_PATH}")
    print(f"Threshold saved to: {THRESHOLD_PATH}")
    print(f"Metrics saved to: {METRICS_PATH}")


if __name__ == "__main__":
    main()
