ENDPOINTS = [
    {
        "route": "/v1/predict/fraud",
        "method": "POST",
        "service": "fraud-inference-api",
        "model": "XGBoost_Fraud_v2",
    },
    {
        "route": "/v1/predict/credit-limit",
        "method": "POST",
        "service": "credit-decision-api",
        "model": "LightGBM_CreditLimit_v1",
    },
]