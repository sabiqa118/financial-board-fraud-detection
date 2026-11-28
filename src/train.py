
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.metrics import average_precision_score

from xgboost import XGBClassifier


# 1. Project paths
BASE_DIR = Path(__file__).resolve().parents[1]

TRAIN_PATH = BASE_DIR / "data" / "fraudTrain.csv"
TEST_PATH = BASE_DIR / "data" / "fraudTest.csv"

MODEL_DIR = BASE_DIR / "models"
MODEL_PATH = MODEL_DIR / "best_model.pkl"


# 2. Feature engineering functions
def haversine(lat1, lon1, lat2, lon2):
    """Calculate distance between two geographical coordinates."""

    lat1, lon1, lat2, lon2 = map(
        np.radians, [lat1, lon1, lat2, lon2]
    )

    a = (
        np.sin((lat2 - lat1) / 2) ** 2
        + np.cos(lat1)
        * np.cos(lat2)
        * np.sin((lon2 - lon1) / 2) ** 2
    )

    return 6371 * 2 * np.arcsin(np.sqrt(a))


def prepare(path):
    """Load data and create engineered features."""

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
        df["lat"],
        df["long"],
        df["merch_lat"],
        df["merch_long"]
    )

    return df


# 3. Define features
NUM_COLS = [
    "amt",
    "hour",
    "day_of_week",
    "age",
    "city_pop",
    "distance_km"
]

CAT_COLS = [
    "category",
    "gender"
]

FEATURE_COLS = NUM_COLS + CAT_COLS
TARGET = "is_fraud"


# 4. Create preprocessing pipeline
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


# 5. Train the model
def main():

    print("Loading datasets...")

    train = prepare(TRAIN_PATH)
    test = prepare(TEST_PATH)

    X_train = train[FEATURE_COLS]
    y_train = train[TARGET]

    X_test = test[FEATURE_COLS]
    y_test = test[TARGET]

    print("Training XGBoost...")

    # Handle class imbalance
    ratio = (y_train == 0).sum() / (y_train == 1).sum()

    xgb_model = XGBClassifier(
        n_estimators=300,
        max_depth=6,
        learning_rate=0.1,
        scale_pos_weight=ratio,
        n_jobs=-1,
        random_state=42,
        eval_metric="aucpr"
    )

    pipeline = make_pipeline(xgb_model)

    pipeline.fit(X_train, y_train)

    # 6. Evaluate model
    probabilities = pipeline.predict_proba(X_test)[:, 1]

    pr_auc = average_precision_score(
        y_test, probabilities
    )

    print(f"Test PR-AUC: {pr_auc:.3f}")

    # 7. Save trained model
    MODEL_DIR.mkdir(parents=True, exist_ok=True)

    joblib.dump(pipeline, MODEL_PATH)

    print(f"Model saved to: {MODEL_PATH}")


if __name__ == "__main__":
    main()
