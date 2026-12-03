"""
Run from the project root:  pytest
"""

import numpy as np
import pandas as pd

from features import build_features, HISTORY_NUM_COLS


def make_transactions():
    """Two cards, a few transactions each, in the raw Kaggle format."""
    rows = [
        # card 1
        ("2020-01-01 10:00:00", 1, 50.0, "grocery_pos"),
        ("2020-01-02 10:00:00", 1, 30.0, "grocery_pos"),
        ("2020-01-02 10:30:00", 1, 20.0, "gas_transport"),
        ("2020-01-03 23:00:00", 1, 400.0, "grocery_pos"),
        # card 2
        ("2020-01-01 12:00:00", 2, 10.0, "shopping_net"),
        ("2020-01-01 12:10:00", 2, 90.0, "shopping_net"),
    ]
    df = pd.DataFrame(rows, columns=["trans_date_trans_time", "cc_num", "amt", "category"])
    df["gender"] = "F"
    df["dob"] = "1990-05-05"
    df["lat"], df["long"] = 40.0, -75.0
    df["merch_lat"], df["merch_long"] = 40.1, -75.1
    df["city_pop"] = 1000
    return df


def test_known_values():
    f = build_features(make_transactions())
    big = f.iloc[3]  # card 1: $400 grocery after 50, 30, 20

    assert np.isclose(big["amt_ratio_user"], 400 / np.mean([50, 30, 20]))
    assert np.isclose(big["amt_ratio_cat"], 400 / np.mean([50, 30]))
    assert big["first_in_category"] == 0
    assert np.isclose(big["secs_since_prev"], (36 * 60 + 30) * 60)  # 10:30 -> 23:00 next day
    assert big["n_txn_24h"] == 0

    gas = f.iloc[2]
    assert gas["first_in_category"] == 1
    assert gas["n_txn_1h"] == 1          # the 10:00 grocery purchase
    assert np.isclose(gas["amt_sum_24h"], 30.0)

    first = f.iloc[0]
    assert np.isnan(first["amt_ratio_user"])   # no history yet
    assert np.isnan(first["secs_since_prev"])


def test_no_leakage_from_future():
    """Adding later transactions must not change features of earlier ones."""
    df = make_transactions()
    before = build_features(df)

    future = pd.DataFrame([
        ("2020-02-01 09:00:00", 1, 999.0, "grocery_pos"),
        ("2020-02-01 09:05:00", 2, 999.0, "shopping_net"),
    ], columns=["trans_date_trans_time", "cc_num", "amt", "category"])
    for col in ["gender", "dob", "lat", "long", "merch_lat", "merch_long", "city_pop"]:
        future[col] = df[col].iloc[0]

    after = build_features(pd.concat([df, future], ignore_index=True)).iloc[: len(df)]

    pd.testing.assert_frame_equal(before[HISTORY_NUM_COLS], after[HISTORY_NUM_COLS])


def test_api_style_scoring_matches_training():
    """
    The API scores one new transaction as: history rows + the new row.
    That must give the same features as computing over the full table.
    """
    df = make_transactions()
    full = build_features(df)

    card1 = df[df["cc_num"] == 1]
    history, new = card1.iloc[:-1], card1.iloc[[-1]]
    api_row = build_features(pd.concat([history, new], ignore_index=True)).iloc[-1]

    pd.testing.assert_series_equal(
        full.loc[new.index[0], HISTORY_NUM_COLS].astype(float),
        api_row[HISTORY_NUM_COLS].astype(float),
        check_names=False,
    )