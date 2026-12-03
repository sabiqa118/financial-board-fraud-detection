"""
FastAPI service: scores transactions and serves data for the Next.js app.

Run from the project root:
    uvicorn api.main:app --reload
Docs: http://localhost:8000/docs
"""

import json
import os
from contextlib import asynccontextmanager
from datetime import datetime
from decimal import Decimal
from pathlib import Path

import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from api.db import pool
from api.scoring import MODEL_DIR, MODEL_VERSION, score_transaction

HISTORY_COLUMNS = [
    "trans_date_trans_time", "cc_num", "amt", "category", "merch_lat",
    "merch_long", "gender", "dob", "lat", "long", "city_pop",
]

TRANSACTION_FIELDS = """
    id, customer_id, trans_num, trans_time, amt, category, merchant,is_fraud_label,
    score, tier, reasons, model_version, status
"""


@asynccontextmanager
async def lifespan(app):
    pool.open()
    yield
    pool.close()


app = FastAPI(title="Fraud Detection API", version=MODEL_VERSION, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("ALLOWED_ORIGINS", "http://localhost:3000").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request bodies
class TransactionIn(BaseModel):
    customer_id: int
    amt: float = Field(gt=0)
    category: str
    merchant: str = "Unknown merchant"
    trans_time: datetime | None = None      # default: now
    merch_lat: float | None = None          # default: customer's home location
    merch_long: float | None = None
    trans_num: str | None = None


class FeedbackIn(BaseModel):
    was_me: bool


# Helpers
def clean(row):
    """Make a DB row JSON-friendly."""
    out = {}
    for key, value in row.items():
        if isinstance(value, Decimal):
            value = float(value)
        out[key] = value
    return out


def get_customer(cur, customer_id):
    cur.execute("SELECT * FROM customers WHERE id = %s", (customer_id,))
    customer = cur.fetchone()
    if customer is None:
        raise HTTPException(404, f"Customer {customer_id} not found")
    return customer


def load_history(cur, customer_id, until):
    cur.execute(
        """
        SELECT t.trans_time AS trans_date_trans_time, t.customer_id AS cc_num,
               t.amt::float8 AS amt, t.category, t.merch_lat, t.merch_long,
               c.gender, c.dob, c.lat, c.long, c.city_pop
        FROM transactions t JOIN customers c ON c.id = t.customer_id
        WHERE t.customer_id = %s AND t.trans_time <= %s
        ORDER BY t.trans_time, t.id
        """,
        (customer_id, until),
    )
    return pd.DataFrame(cur.fetchall(), columns=HISTORY_COLUMNS)


def score_and_maybe_save(cur, txn: TransactionIn, save: bool, label=None):
    customer = get_customer(cur, txn.customer_id)
    trans_time = txn.trans_time or datetime.now()
    merch_lat = txn.merch_lat if txn.merch_lat is not None else customer["lat"]
    merch_long = txn.merch_long if txn.merch_long is not None else customer["long"]

    history = load_history(cur, txn.customer_id, trans_time)
    new_raw = {
        "trans_date_trans_time": trans_time, "cc_num": txn.customer_id,
        "amt": txn.amt, "category": txn.category,
        "merch_lat": merch_lat, "merch_long": merch_long,
        "gender": customer["gender"], "dob": customer["dob"],
        "lat": customer["lat"], "long": customer["long"],
        "city_pop": customer["city_pop"],
    }
    result = score_transaction(history, new_raw)

    if not save:
        return result

    status = "scored" if result["tier"] == "low" else "pending_review"
    cur.execute(
        f"""
        INSERT INTO transactions
            (customer_id, trans_num, trans_time, amt, category, merchant,
             merch_lat, merch_long, is_fraud_label, score, tier, reasons,
             model_version, status)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        RETURNING {TRANSACTION_FIELDS}
        """,
        (
            txn.customer_id, txn.trans_num, trans_time, txn.amt, txn.category,
            txn.merchant, merch_lat, merch_long, label, result["score"],
            result["tier"], json.dumps(result["reasons"]), result["model_version"], status,
        ),
    )
    saved = clean(cur.fetchone())
    saved["thresholds"] = result["thresholds"]
    return saved


# Endpoints
@app.get("/health")
def health():
    return {"status": "ok", "model_version": MODEL_VERSION}


@app.get("/model")
def model_info():
    """Metrics, thresholds and PR curve for the evaluation page."""
    return {
        "thresholds": json.loads((MODEL_DIR / "thresholds.json").read_text()),
        "metrics": json.loads((MODEL_DIR / "metrics.json").read_text()),
        "pr_curve": json.loads((MODEL_DIR / "pr_curve.json").read_text()),
    }


@app.get("/customers")
def list_customers():
    with pool.connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT c.id, c.first_name, c.last_name, c.card_last4, c.city, c.state,
                   (SELECT count(*) FROM transactions t
                     WHERE t.customer_id = c.id AND t.status = 'pending_review') AS pending_reviews,
                   (SELECT count(*) FROM replay_queue q WHERE q.customer_id = c.id) AS queued
            FROM customers c ORDER BY c.id
            """
        )
        return cur.fetchall()


@app.get("/customers/{customer_id}/transactions")
def customer_transactions(
    customer_id: int,
    limit: int = Query(50, le=500),
    flagged_only: bool = False,
):
    with pool.connection() as conn, conn.cursor() as cur:
        get_customer(cur, customer_id)
        flagged = "AND tier IN ('review', 'high')" if flagged_only else ""
        cur.execute(
            f"""
            SELECT {TRANSACTION_FIELDS} FROM transactions
            WHERE customer_id = %s {flagged}
            ORDER BY trans_time DESC, id DESC LIMIT %s
            """,
            (customer_id, limit),
        )
        return [clean(row) for row in cur.fetchall()]


@app.get("/customers/{customer_id}/summary")
def customer_summary(customer_id: int):
    """Spending by category (last 30 days) and by month (last 12 months),
    counted back from the customer's most recent transaction."""
    with pool.connection() as conn, conn.cursor() as cur:
        customer = get_customer(cur, customer_id)
        cur.execute("SELECT max(trans_time) AS latest FROM transactions WHERE customer_id = %s", (customer_id,))
        latest = cur.fetchone()["latest"]
        if latest is None:
            return {"customer": customer, "by_category": [], "by_month": []}

        cur.execute(
            """
            SELECT category, sum(amt)::float8 AS total, count(*) AS n
            FROM transactions
            WHERE customer_id = %s AND trans_time > %s - interval '30 days'
              AND status <> 'reported_fraud'
            GROUP BY category ORDER BY total DESC
            """,
            (customer_id, latest),
        )
        by_category = cur.fetchall()

        cur.execute(
            """
            SELECT to_char(date_trunc('month', trans_time), 'YYYY-MM') AS month,
                   sum(amt)::float8 AS total, count(*) AS n
            FROM transactions
            WHERE customer_id = %s AND trans_time > %s - interval '12 months'
              AND status <> 'reported_fraud'
            GROUP BY 1 ORDER BY 1
            """,
            (customer_id, latest),
        )
        by_month = cur.fetchall()

        public = {k: customer[k] for k in ("id", "first_name", "last_name", "card_last4", "city", "state")}
        return {"customer": public, "as_of": latest, "by_category": by_category, "by_month": by_month}


@app.post("/score")
def score_only(txn: TransactionIn):
    """Score a transaction WITHOUT saving it (for testing)."""
    with pool.connection() as conn, conn.cursor() as cur:
        return score_and_maybe_save(cur, txn, save=False)


@app.post("/transactions")
def create_transaction(txn: TransactionIn):
    """Score a new transaction and save it."""
    with pool.connection() as conn, conn.cursor() as cur:
        return score_and_maybe_save(cur, txn, save=True)


@app.post("/transactions/{transaction_id}/feedback")
def give_feedback(transaction_id: int, body: FeedbackIn):
    """Answer to 'Is this you?'."""
    with pool.connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT status FROM transactions WHERE id = %s", (transaction_id,))
        row = cur.fetchone()
        if row is None:
            raise HTTPException(404, "Transaction not found")
        if row["status"] == "history":
            raise HTTPException(409, "Imported history transactions cannot get feedback")

        new_status = "confirmed" if body.was_me else "reported_fraud"
        cur.execute("INSERT INTO feedback (transaction_id, was_me) VALUES (%s, %s)", (transaction_id, body.was_me))
        cur.execute(
            f"UPDATE transactions SET status = %s WHERE id = %s RETURNING {TRANSACTION_FIELDS}",
            (new_status, transaction_id),
        )
        return clean(cur.fetchone())


@app.post("/demo/customers/{customer_id}/next")
def replay_next(customer_id: int):
    """Take the customer's next queued transaction and process it as if it just happened."""
    with pool.connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT * FROM replay_queue WHERE customer_id = %s
            ORDER BY trans_time, id LIMIT 1 FOR UPDATE SKIP LOCKED
            """,
            (customer_id,),
        )
        queued = cur.fetchone()
        if queued is None:
            raise HTTPException(404, "No queued transactions left for this customer")

        cur.execute("DELETE FROM replay_queue WHERE id = %s", (queued["id"],))
        txn = TransactionIn(
            customer_id=customer_id, amt=float(queued["amt"]), category=queued["category"],
            merchant=queued["merchant"], trans_time=queued["trans_time"],
            merch_lat=queued["merch_lat"], merch_long=queued["merch_long"],
            trans_num=queued["trans_num"],
        )
        saved = score_and_maybe_save(cur, txn, save=True, label=queued["is_fraud_label"])
        saved["dataset_label"] = queued["is_fraud_label"]   # ground truth, demo only
        return saved