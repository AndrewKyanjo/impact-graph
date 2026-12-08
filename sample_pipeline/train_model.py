MODELS = [
    {
        "name": "XGBoost_Fraud_v2",
        "algorithm": "XGBoost",
        "artifact_path": "artifacts/xgboost_fraud_v2.json",
        "features": ["risk_score", "high_value_ratio", "tx_velocity_24h", "credit_score"],
    },
    {
        "name": "LightGBM_CreditLimit_v1",
        "algorithm": "LightGBM",
        "artifact_path": "artifacts/lgbm_credit_v1.txt",
        "features": ["credit_score", "account_age_days"],
    },
]