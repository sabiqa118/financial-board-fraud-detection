"""
Fill the database with demo customers from the Kaggle data.

For each chosen card:
  - earlier transactions go into `transactions` as history (not scored),
  - later transactions go into `replay_queue`, to be "replayed" one by one
    through the API as if they were happening live.

For cards that have fraud in the test period, the replay starts 3 days
before their first fraud, so the demo reaches it quickly.

Run from the project root (DATABASE_URL must be set, e.g. in .env):
    python scripts/seed_db.py --reset
"""

import argparse
import os
from pathlib import Path

import numpy as np
import pandas as pd
import psycopg
from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data"
SCHEMA_PATH = BASE_DIR / "db" / "schema.sql"

COLS = [
    "trans_date_trans_time", "cc_num", "merchant", "category", "amt",
    "first", "last", "gender", "city", "state", "lat", "long", "city_pop",
    "dob", "trans_num", "merch_lat", "merch_long", "is_fraud",
]

TXN_COLS = [
    "customer_id", "trans_num", "trans_time", "amt", "category",
    "merchant", "merch_lat", "merch_long", "is_fraud_label",
]


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--customers", type=int, default=8, help="total demo customers")
    parser.add_argument("--with-fraud", type=int, default=5, help="how many of them have fraud in the replay period")
    parser.add_argument("--max-queue", type=int, default=300, help="max replay transactions per customer")
    parser.add_argument("--reset", action="store_true", help="drop and recreate all tables first")
    parser.add_argument("--seed", type=int, default=42)
    return parser.parse_args()


def main():
    args = parse_args()
    load_dotenv(BASE_DIR / ".env")
    database_url = os.environ["DATABASE_URL"]
    rng = np.random.default_rng(args.seed)

    print("Loading CSV files...")
    train = pd.read_csv(DATA_DIR / "fraudTrain.csv", usecols=COLS)
    test = pd.read_csv(DATA_DIR / "fraudTest.csv", usecols=COLS)
    test_start = pd.to_datetime(test["trans_date_trans_time"]).min()
    data = pd.concat([train, test], ignore_index=True)
    data["trans_date_trans_time"] = pd.to_datetime(data["trans_date_trans_time"])

    # Pick customers: some with fraud after test_start, some without
    after = data[data["trans_date_trans_time"] >= test_start]
    fraud_cards = after.loc[after["is_fraud"] == 1, "cc_num"].unique()
    clean_cards = np.setdiff1d(data["cc_num"].unique(), data.loc[data["is_fraud"] == 1, "cc_num"].unique())

    n_fraud = min(args.with_fraud, len(fraud_cards))
    n_clean = min(args.customers - n_fraud, len(clean_cards))
    chosen = list(rng.choice(fraud_cards, n_fraud, replace=False)) + list(rng.choice(clean_cards, n_clean, replace=False))
    print(f"Chosen {n_fraud} cards with fraud and {n_clean} without.")

    with psycopg.connect(database_url) as conn:
        with conn.cursor() as cur:
            if args.reset:
                print("Recreating tables...")
                cur.execute(SCHEMA_PATH.read_text())

            for cc_num in chosen:
                rows = data[data["cc_num"] == cc_num].sort_values("trans_date_trans_time")
                person = rows.iloc[0]

                cur.execute(
                    """
                    INSERT INTO customers
                        (cc_num, card_last4, first_name, last_name, gender, dob,
                         city, state, lat, long, city_pop)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    RETURNING id
                    """,
                    (
                        int(cc_num), str(cc_num)[-4:], person["first"], person["last"],
                        person["gender"], person["dob"], person["city"], person["state"],
                        float(person["lat"]), float(person["long"]), int(person["city_pop"]),
                    ),
                )
                customer_id = cur.fetchone()[0]

                # Where does the replay start?
                card_fraud = rows[(rows["is_fraud"] == 1) & (rows["trans_date_trans_time"] >= test_start)]
                if len(card_fraud):
                    replay_start = card_fraud["trans_date_trans_time"].min() - pd.Timedelta(days=3)
                else:
                    replay_start = test_start

                history = rows[rows["trans_date_trans_time"] < replay_start]
                queue = rows[rows["trans_date_trans_time"] >= replay_start].head(args.max_queue)

                def records(frame):
                    for r in frame.itertuples(index=False):
                        yield (
                            customer_id, r.trans_num, r.trans_date_trans_time.to_pydatetime(),
                            float(r.amt), r.category, r.merchant,
                            float(r.merch_lat), float(r.merch_long), int(r.is_fraud),
                        )

                with cur.copy(f"COPY transactions ({', '.join(TXN_COLS)}) FROM STDIN") as copy:
                    for record in records(history):
                        copy.write_row(record)

                with cur.copy(f"COPY replay_queue ({', '.join(TXN_COLS)}) FROM STDIN") as copy:
                    for record in records(queue):
                        copy.write_row(record)

                print(
                    f"  customer {customer_id}: {person['first']} {person['last']} "
                    f"(card ...{str(cc_num)[-4:]})  history={len(history)}  "
                    f"queue={len(queue)}  fraud_in_queue={int(queue['is_fraud'].sum())}"
                )

        conn.commit()
    print("Done.")


if __name__ == "__main__":
    main()