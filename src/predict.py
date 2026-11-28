
from pathlib import Path

import joblib
import pandas as pd

# Project paths
BASE_DIR = Path(__file__).resolve().parents[1]
MODEL_PATH = BASE_DIR / "models" / "best_model.pkl"

# Load trained pipeline
model = joblib.load(MODEL_PATH)


def predict_transaction(transaction):
    """
    Predict whether a transaction is fraudulent.

    transaction: dictionary containing transaction details.
    """

    # Convert dictionary into DataFrame
    df = pd.DataFrame([transaction])

    # Get fraud probability
    fraud_probability = model.predict_proba(df)[0, 1]

    # Apply decision threshold
    threshold = 0.98

    prediction = int(fraud_probability >= threshold)

    return {
        "prediction": prediction,
        "fraud_probability": float(fraud_probability),
        "result": (
            "Fraudulent" if prediction == 1
            else "Legitimate"
        )
    }


if __name__ == "__main__":

    # Example transaction
    sample_transaction = {
        "amt": 150.00,
        "hour": 23,
        "day_of_week": 5,
        "age": 35,
        "city_pop": 50000,
        "distance_km": 10.5,
        "category": "shopping_net",
        "gender": "F"
    }

    result = predict_transaction(sample_transaction)

    print("\nTransaction Analysis")
    print("--------------------")
    print(f"Result: {result['result']}")
    print(
        f"Fraud probability: "
        f"{result['fraud_probability']:.2%}"
    )
