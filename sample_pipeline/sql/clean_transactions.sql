-- TRANSFORM: clean_transactions
-- INPUTS: raw_transactions.amount, raw_transactions.currency, raw_transactions.customer_id, fx_rates.usd_rate
-- OUTPUTS: clean_transactions.amount_usd, clean_transactions.customer_id
SELECT
    t.customer_id,
    t.amount * f.usd_rate AS amount_usd
FROM raw.raw_transactions t
JOIN raw.fx_rates f ON t.currency = f.currency;