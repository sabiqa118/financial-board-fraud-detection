-- Database schema for the fraud-detection finance dashboard.
-- WARNING: running this file deletes existing tables and their data.

DROP TABLE IF EXISTS feedback;
DROP TABLE IF EXISTS replay_queue;
DROP TABLE IF EXISTS transactions;
DROP TABLE IF EXISTS customers;

-- One row per demo customer (one card each in the Kaggle data)
CREATE TABLE customers (
    id          SERIAL PRIMARY KEY,
    cc_num      BIGINT UNIQUE NOT NULL,   -- never sent to the frontend
    card_last4  TEXT NOT NULL,
    first_name  TEXT NOT NULL,
    last_name   TEXT NOT NULL,
    gender      TEXT NOT NULL,
    dob         DATE NOT NULL,
    city        TEXT,
    state       TEXT,
    lat         DOUBLE PRECISION NOT NULL,
    long        DOUBLE PRECISION NOT NULL,
    city_pop    INTEGER NOT NULL
);

-- Every transaction the app knows about
--   status = 'history'        imported past transaction (not scored)
--            'scored'         scored by the model, no action needed
--            'pending_review' flagged, waiting for "Is this you?"
--            'confirmed'      customer said "yes, this was me"
--            'reported_fraud' customer said "no, this wasn't me"
CREATE TABLE transactions (
    id            BIGSERIAL PRIMARY KEY,
    customer_id   INTEGER NOT NULL REFERENCES customers(id),
    trans_num     TEXT UNIQUE,
    trans_time    TIMESTAMP NOT NULL,
    amt           NUMERIC(12, 2) NOT NULL,
    category      TEXT NOT NULL,
    merchant      TEXT NOT NULL,
    merch_lat     DOUBLE PRECISION NOT NULL,
    merch_long    DOUBLE PRECISION NOT NULL,
    is_fraud_label SMALLINT,              -- ground truth from the dataset (demo only, never used for scoring)
    score         REAL,
    tier          TEXT,                   -- 'low' | 'review' | 'high'
    reasons       JSONB,
    model_version TEXT,
    status        TEXT NOT NULL DEFAULT 'history',
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX transactions_customer_time ON transactions (customer_id, trans_time);

-- Later transactions waiting to be "replayed" as if they arrived live
CREATE TABLE replay_queue (
    id            BIGSERIAL PRIMARY KEY,
    customer_id   INTEGER NOT NULL REFERENCES customers(id),
    trans_num     TEXT UNIQUE,
    trans_time    TIMESTAMP NOT NULL,
    amt           NUMERIC(12, 2) NOT NULL,
    category      TEXT NOT NULL,
    merchant      TEXT NOT NULL,
    merch_lat     DOUBLE PRECISION NOT NULL,
    merch_long    DOUBLE PRECISION NOT NULL,
    is_fraud_label SMALLINT
);

CREATE INDEX replay_queue_customer_time ON replay_queue (customer_id, trans_time);

-- Answers to "Is this you?"
CREATE TABLE feedback (
    id             BIGSERIAL PRIMARY KEY,
    transaction_id BIGINT NOT NULL REFERENCES transactions(id),
    was_me         BOOLEAN NOT NULL,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);