CREATE TABLE raw.raw_transactions (
    tx_id VARCHAR,
    customer_id VARCHAR,
    amount FLOAT,
    currency VARCHAR,
    created_at TIMESTAMP
);

CREATE TABLE raw.customer_profiles (
    customer_id VARCHAR,
    credit_score INT,
    account_age_days INT
);

CREATE TABLE raw.fx_rates (
    currency VARCHAR,
    usd_rate FLOAT
);