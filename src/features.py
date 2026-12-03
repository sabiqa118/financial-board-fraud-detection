"""
Feature engineering shared by training (src/train.py) and the API (api/).

Both import the SAME functions, so a transaction gets identical features
whether it is scored during training or live through the API.

Input: a DataFrame with the raw Kaggle columns
    trans_date_trans_time, cc_num, amt, category, gender, dob,
    lat, long, city_pop, merch_lat, merch_long

History features only ever look at EARLIER transactions of the same card,
so there is no leakage from the future.
"""

import numpy as np
import pandas as pd


# Feature lists

# v1 = the original model (no customer history)
BASE_NUM_COLS = [
    "amt", "hour", "day_of_week",
    "age", "city_pop", "distance_km",
]

# v2 adds these per-customer history features
HISTORY_NUM_COLS = [
    "amt_ratio_user",     # amount / this customer's average past amount
    "amt_ratio_cat",      # amount / this customer's average past amount in this category
    "first_in_category",  # 1 if the customer never used this category before
    "secs_since_prev",    # seconds since the customer's previous transaction
    "n_txn_1h",           # number of the customer's transactions in the previous hour
    "n_txn_24h",          # ... in the previous 24 hours
    "amt_sum_24h",        # total amount spent in the previous 24 hours
]

CAT_COLS = ["category", "gender"]

FEATURE_COLS_V1 = BASE_NUM_COLS + CAT_COLS
FEATURE_COLS_V2 = BASE_NUM_COLS + HISTORY_NUM_COLS + CAT_COLS


# Base features (one row at a time)

def haversine(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(np.radians, [lat1, lon1, lat2, lon2])
    a = (
        np.sin((lat2 - lat1) / 2) ** 2
        + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    )
    return 6371 * 2 * np.arcsin(np.sqrt(a))


def add_base_features(df):
    df = df.copy()
    df["trans_date_trans_time"] = pd.to_datetime(df["trans_date_trans_time"])
    df["dob"] = pd.to_datetime(df["dob"])

    df["hour"] = df["trans_date_trans_time"].dt.hour
    df["day_of_week"] = df["trans_date_trans_time"].dt.dayofweek
    df["age"] = (df["trans_date_trans_time"] - df["dob"]).dt.days // 365
    df["distance_km"] = haversine(
        df["lat"], df["long"], df["merch_lat"], df["merch_long"]
    )
    return df


# History features (need all earlier transactions of the card)

def _window_stats(times_ns, amounts, window_ns):
    """
    For each transaction i (times sorted ascending), count the EARLIER
    transactions j < i with time >= time_i - window, and sum their amounts.
    """
    left = np.searchsorted(times_ns, times_ns - window_ns, side="left")
    position = np.arange(len(times_ns))
    count = position - left

    prefix = np.concatenate([[0.0], np.cumsum(amounts)])
    total = prefix[position] - prefix[left]
    return count, total


def add_history_features(df):
    """
    Adds HISTORY_NUM_COLS. Rows are processed per card in time order
    (ties keep their original order). The returned frame keeps the
    original row order and index.
    """
    df = df.copy()
    df["trans_date_trans_time"] = pd.to_datetime(df["trans_date_trans_time"])

    original_index = df.index
    df["_row"] = np.arange(len(df))
    df = df.sort_values(
        ["cc_num", "trans_date_trans_time", "_row"], kind="mergesort"
    )

    card = df.groupby("cc_num", sort=False)
    card_cat = df.groupby(["cc_num", "category"], sort=False)

    # Average of the customer's previous amounts (excluding this one)
    n_prev = card.cumcount()
    prev_sum = card["amt"].cumsum() - df["amt"]
    prev_mean = prev_sum / n_prev.replace(0, np.nan)
    df["amt_ratio_user"] = df["amt"] / prev_mean

    # Same, within the category
    n_prev_cat = card_cat.cumcount()
    prev_sum_cat = card_cat["amt"].cumsum() - df["amt"]
    prev_mean_cat = prev_sum_cat / n_prev_cat.replace(0, np.nan)
    df["amt_ratio_cat"] = df["amt"] / prev_mean_cat
    df["first_in_category"] = (n_prev_cat == 0).astype(int)

    # Time since the previous transaction
    df["secs_since_prev"] = (
        card["trans_date_trans_time"].diff().dt.total_seconds()
    )

    # Rolling 1h / 24h windows (earlier transactions only)
    n_1h = np.zeros(len(df))
    n_24h = np.zeros(len(df))
    sum_24h = np.zeros(len(df))

    times_all = df["trans_date_trans_time"].to_numpy().astype("datetime64[ns]").astype(np.int64)
    amts_all = df["amt"].to_numpy(dtype=float)
    hour_ns = 3600 * 10**9

    for positions in card.indices.values():
        positions = np.sort(positions)
        times = times_all[positions]
        amts = amts_all[positions]

        count_1h, _ = _window_stats(times, amts, hour_ns)
        count_24h, total_24h = _window_stats(times, amts, 24 * hour_ns)

        n_1h[positions] = count_1h
        n_24h[positions] = count_24h
        sum_24h[positions] = total_24h

    df["n_txn_1h"] = n_1h
    df["n_txn_24h"] = n_24h
    df["amt_sum_24h"] = sum_24h

    # Back to the original order
    df = df.sort_values("_row").drop(columns="_row")
    df.index = original_index
    return df


def build_features(df):
    """Base + history features. Use this everywhere."""
    return add_history_features(add_base_features(df))