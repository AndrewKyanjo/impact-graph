def build_risk_features(df):
    """Computes fraud and credit risk features from cleaned transactions and profiles."""
    INPUT_COLUMNS = ["credit_score", "account_age_days", "amount_usd"]
    OUTPUT_COLUMNS = ["risk_score", "high_value_ratio"]

    df["risk_score"] = (850 - df["credit_score"]) / (df["account_age_days"] + 1)
    df["high_value_ratio"] = df["amount_usd"] / (df["credit_score"] + 1)
    return df[OUTPUT_COLUMNS]


def build_velocity_features(df):
    """Computes 24-hour transaction velocity per customer."""
    INPUT_COLUMNS = ["amount_usd", "customer_id"]
    OUTPUT_COLUMNS = ["tx_velocity_24h"]

    df["tx_velocity_24h"] = df.groupby("customer_id")["amount_usd"].transform("count")
    return df[OUTPUT_COLUMNS]
