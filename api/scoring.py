"""
Loads model v2 once and scores one transaction against the customer's history.
"""

import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import xgboost as xgb

BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE_DIR / "src"))   # so we can import src/features.py

from features import build_features, FEATURE_COLS_V2, CAT_COLS  # noqa: E402

MODEL_DIR = BASE_DIR / "models" / "v2"

model = joblib.load(MODEL_DIR / "model.joblib")
config = json.loads((MODEL_DIR / "thresholds.json").read_text())
MODEL_VERSION = config["model_version"]
BLOCK_THRESHOLD = config["block"]
REVIEW_THRESHOLD = config["review"]

_preprocessor = model.named_steps["pre"]
_booster = model.named_steps["model"].get_booster()

# Map every transformed column back to its original feature
# ("cat__category_shopping_net" -> "category")
_original_feature = []
for name in _preprocessor.get_feature_names_out():
    column = name.split("__", 1)[1]
    for cat in CAT_COLS:
        if column.startswith(cat + "_"):
            column = cat
    _original_feature.append(column)


def tier_for(score):
    if score >= BLOCK_THRESHOLD:
        return "high"
    if score >= REVIEW_THRESHOLD:
        return "review"
    return "low"


def _describe(feature, row):
    """Turn a feature into a sentence a customer understands."""
    amt = row["amt"]
    if feature == "amt_ratio_user" and pd.notna(row["amt_ratio_user"]) and row["amt_ratio_user"] >= 1.5:
        return f"${amt:,.2f} is {row['amt_ratio_user']:.1f}x your usual spend"
    if feature == "amt_ratio_cat" and pd.notna(row["amt_ratio_cat"]) and row["amt_ratio_cat"] >= 1.5:
        return f"{row['amt_ratio_cat']:.1f}x what you usually spend on {row['category']}"
    if feature == "first_in_category" and row["first_in_category"] == 1:
        return f"First purchase in category {row['category']}"
    if feature == "secs_since_prev" and pd.notna(row["secs_since_prev"]):
        minutes = row["secs_since_prev"] / 60
        if minutes < 120:
            unit = "minute" if round(minutes) == 1 else "minutes"
            return f"Only {minutes:.0f} {unit} after your previous purchase"
        return f"{minutes / 60:.0f} hours since your previous purchase"
    if feature == "n_txn_1h" and row["n_txn_1h"] >= 2:
        return f"{int(row['n_txn_1h'])} other purchases in the last hour"
    if feature == "n_txn_24h" and row["n_txn_24h"] >= 5:
        return f"{int(row['n_txn_24h'])} other purchases in the last 24 hours"
    if feature == "amt_sum_24h" and row["amt_sum_24h"] > 0:
        return f"${row['amt_sum_24h']:,.2f} already spent in the last 24 hours"
    if feature == "hour" and (row["hour"] >= 22 or row["hour"] < 5):
        return f"Unusual time of day ({int(row['hour']):02d}:00)"
    if feature == "amt":
        ratio = row["amt_ratio_user"]
        if pd.notna(ratio) and ratio < 0.5:
            return f"Unusually small amount (${amt:,.2f}), a common card-testing pattern"
        if amt >= 200 or (pd.notna(ratio) and ratio >= 1.5):
            return f"Large amount (${amt:,.2f})"
        return f"Unusual amount (${amt:,.2f})"
    if feature == "category" and row["category"] in ("shopping_net", "misc_net", "grocery_pos"):
        return f"Category {row['category']} has a high fraud rate"
    if feature == "distance_km" and row["distance_km"] >= 50:
        return f"Merchant is {row['distance_km']:.0f} km from your home"
    return None


def explain(row_df, top_n=3):
    """Top features that pushed the score UP (XGBoost's built-in SHAP values)."""
    X = _preprocessor.transform(row_df[FEATURE_COLS_V2])
    contributions = _booster.predict(xgb.DMatrix(X), pred_contribs=True)[0][:-1]  # last = bias

    per_feature = {}
    for feature, value in zip(_original_feature, contributions):
        per_feature[feature] = per_feature.get(feature, 0.0) + float(value)

    row = row_df.iloc[0]
    reasons = []
    for feature, value in sorted(per_feature.items(), key=lambda item: -item[1]):
        if value <= 0 or len(reasons) >= top_n:
            break
        text = _describe(feature, row)
        if text:
            reasons.append({"feature": feature, "impact": round(value, 3), "text": text})
    return reasons


def score_transaction(history, new_txn):
    """
    history: DataFrame of the customer's earlier transactions (raw columns)
    new_txn: dict with the same raw columns for the new transaction
    """
    new_row = pd.DataFrame([new_txn])
    if history.empty:
        combined = new_row          # brand-new customer, no history yet
    else:
        combined = pd.concat([history, new_row], ignore_index=True)
    features = build_features(combined)
    row_df = features.iloc[[-1]]

    score = float(model.predict_proba(row_df[FEATURE_COLS_V2])[0, 1])
    tier = tier_for(score)
    reasons = explain(row_df) if tier != "low" else []

    return {
        "score": round(score, 4),
        "tier": tier,
        "reasons": reasons,
        "model_version": MODEL_VERSION,
        "thresholds": {"review": REVIEW_THRESHOLD, "block": BLOCK_THRESHOLD},
    }