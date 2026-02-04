# ml_model/config.py
"""
Configuration for ML model and deterministic statistics
Enhanced with false-positive detection thresholds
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

# Optional enhanced features (if available)
OPTIONAL_FEATURES = [
    'avg_ticket_size',
    'balance_volatility'
]

# XGBoost hyperparameters - more conservative settings
XGBOOST_PARAMS = {
    'objective': 'reg:squarederror',
    'n_estimators': 150,
    'max_depth': 3,  # Reduced from 4 for conservative predictions
    'learning_rate': 0.03,  # Reduced from 0.05
    'subsample': 0.7,
    'colsample_bytree': 0.7,
    'random_state': 42,
    'eval_metric': 'rmse',
    'reg_alpha': 0.1,  # L1 regularization
    'reg_lambda': 1.0   # L2 regularization
}

# Training configuration
TRAIN_TEST_SPLIT = 0.2
RANDOM_STATE = 42

# Income Stability thresholds
INCOME_STABILITY_THRESHOLDS = {
    'high': {'income_cv_max': 0.25, 'retention_time_min': 18},
    'medium': {'income_cv_max': 0.5, 'retention_time_min': 10}
}

# Cashflow Reliability thresholds - more conservative
CASHFLOW_RELIABILITY_THRESHOLDS = {
    'high': {
        'inflow_outflow_min': 0.85,
        'inflow_outflow_max': 1.3,
        'time_variance_max': 2.5
    },
    'medium': {
        'inflow_outflow_min': 0.6,
        'inflow_outflow_max': 1.8,
        'time_variance_max': 4.5
    }
}

# Conservative Risk Flags thresholds
RISK_FLAG_THRESHOLDS = {
    'high_income_volatility': 0.7,
    'low_inflow_outflow': 0.4,
    'high_inflow_outflow': 2.5,
    'low_payer_entropy': 0.6,
    'low_retention_time': 5,
    'high_time_variance': 5.5
}

# FALSE-POSITIVE PATTERN DETECTION
# These patterns indicate legitimate personal behavior, NOT business income
FALSE_POSITIVE_PATTERNS = {
    'social_butterfly': {
        'description': 'High payer diversity with small transaction amounts',
        'conditions': {
            'payer_entropy_min': 3.0,
            'avg_ticket_size_max': 500,  # Small amounts
            'merchant_txn_ratio_max': 0.2  # Mostly P2P
        },
        'penalty': 0.4  # Reduce probability by 40%
    },
    'rent_splitter': {
        'description': 'Regular inflows from limited sources (roommate rent splits)',
        'conditions': {
            'credit_frequency_min': 10,
            'avg_unique_payers_max': 5,  # Few payers
            'payer_entropy_max': 2.0,  # Low diversity
            'income_cv_max': 0.3  # Very regular
        },
        'penalty': 0.5  # Reduce probability by 50%
    },
    'casual_seller': {
        'description': 'Burst activity followed by low retention (one-time sales)',
        'conditions': {
            'credit_frequency_min': 8,
            'median_retention_time_max': 4,  # Money doesn't stay
            'income_cv_min': 0.6  # High variability
        },
        'penalty': 0.6  # Reduce probability by 60%
    },
    'low_merchant_activity': {
        'description': 'High activity but almost no merchant transactions',
        'conditions': {
            'credit_frequency_min': 12,
            'merchant_txn_ratio_max': 0.15,  # Very few business expenses
            'avg_unique_payers_min': 3
        },
        'penalty': 0.3  # Reduce probability by 30%
    },
    'balance_instability': {
        'description': 'High balance volatility suggests non-business cash management',
        'conditions': {
            'balance_volatility_min': 0.7,  # If available
            'median_retention_time_max': 6
        },
        'penalty': 0.35  # Reduce probability by 35%
    }
}

# Synthetic label weights - REBALANCED to avoid over-weighting entropy/frequency
SYNTHETIC_LABEL_WEIGHTS = {
    'avg_unique_payers': 0.15,  # Reduced from 0.25
    'payer_entropy': 0.12,  # Reduced from 0.20
    'credit_frequency': 0.10,  # Reduced from 0.15
    'weekend_activity_ratio': 0.08,
    'merchant_txn_ratio': 0.25,  # INCREASED - strong business signal
    'inflow_outflow_ratio': 0.12,
    'median_retention_time': 0.10,  # NEW - business keeps cash longer
    'avg_ticket_size': 0.08  # NEW - larger tickets = business
}

# SHAP configuration
TOP_N_FEATURES = 3

# Conservative adjustment factor
# Applied after model prediction to shift toward conservative bias
CONSERVATIVE_BIAS_FACTOR = 0.85  # Multiply raw predictions by this