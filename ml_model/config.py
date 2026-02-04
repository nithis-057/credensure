# ml_model/config.py
"""
Configuration for ML model and deterministic statistics
"""

# Feature names (contract from Feature Engineering team)
FEATURE_COLUMNS = [
    'avg_unique_payers',
    'payer_entropy',
    'credit_frequency',
    'weekday_activity_ratio',
    'weekend_activity_ratio',
    'time_of_day_variance',
    'median_retention_time',
    'inflow_outflow_ratio',
    'merchant_txn_ratio',
    'income_cv',
    'cluster_id'
]

# XGBoost hyperparameters
XGBOOST_PARAMS = {
    'objective': 'reg:squarederror',
    'n_estimators': 100,
    'max_depth': 4,
    'learning_rate': 0.05,
    'subsample': 0.8,
    'colsample_bytree': 0.8,
    'random_state': 42,
    'eval_metric': 'rmse'
}

# Training configuration
TRAIN_TEST_SPLIT = 0.2
RANDOM_STATE = 42

# Income Stability thresholds
INCOME_STABILITY_THRESHOLDS = {
    'high': {'income_cv_max': 0.3, 'retention_time_min': 15},
    'medium': {'income_cv_max': 0.6, 'retention_time_min': 7}
}

# Cashflow Reliability thresholds
CASHFLOW_RELIABILITY_THRESHOLDS = {
    'high': {
        'inflow_outflow_min': 0.8,
        'inflow_outflow_max': 1.5,
        'time_variance_max': 3.0
    },
    'medium': {
        'inflow_outflow_min': 0.5,
        'inflow_outflow_max': 2.0,
        'time_variance_max': 5.0
    }
}

# Conservative Risk Flags thresholds
RISK_FLAG_THRESHOLDS = {
    'high_income_volatility': 0.8,
    'low_inflow_outflow': 0.3,
    'high_inflow_outflow': 3.0,
    'low_payer_entropy': 0.5,
    'low_retention_time': 3,
    'high_time_variance': 6.0
}

# Synthetic label weights (for heuristic label generation)
SYNTHETIC_LABEL_WEIGHTS = {
    'avg_unique_payers': 0.25,
    'payer_entropy': 0.20,
    'credit_frequency': 0.15,
    'weekend_activity_ratio': 0.10,
    'merchant_txn_ratio': 0.15,
    'inflow_outflow_ratio': 0.15
}

# SHAP configuration
TOP_N_FEATURES = 3