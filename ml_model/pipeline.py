# ml_model/pipeline.py
"""
Complete inference pipeline combining model, statistics, and explainability
"""

import pandas as pd
from typing import Dict
import xgboost as xgb

from .model import predict_probability
from .statistics import (
    compute_income_stability,
    compute_cashflow_reliability,
    generate_conservative_risk_flags
)
from .explainability import get_shap_explanations
from .utils import validate_input_data


def predict_single_user(
    model: xgb.XGBRegressor,
    features: list,
    user_data: pd.DataFrame
) -> Dict:
    """
    Complete inference pipeline for a single user.
    
    This is the main function that combines:
    1. ML model prediction (business-intent probability)
    2. Deterministic statistics (income stability, cashflow reliability)
    3. Conservative risk flags
    4. SHAP-based explanations
    
    Args:
        model: Trained XGBoost model
        features: List of feature names
        user_data: Single-row DataFrame with user features
        
    Returns:
        Dictionary matching the output contract:
        {
            "business_intent_probability": float,
            "income_stability": str,
            "cashflow_reliability": str,
            "risk_flags": List[str],
            "explanations": List[str]
        }
    """
    # Validate input
    validate_input_data(user_data)
    
    if len(user_data) != 1:
        raise ValueError("user_data must contain exactly one row")
    
    # Get single user row
    row = user_data.iloc[0]
    
    # 1. ML Model Prediction
    business_prob = predict_probability(model, features, user_data)
    
    # 2. Deterministic Statistics
    income_stability = compute_income_stability(row)
    cashflow_reliability = compute_cashflow_reliability(row)
    risk_flags = generate_conservative_risk_flags(row)
    
    # 3. SHAP Explanations
    explanations = get_shap_explanations(model, features, user_data)
    
    # 4. Construct output (matches contract exactly)
    output = {
        "business_intent_probability": round(business_prob, 4),
        "income_stability": income_stability,
        "cashflow_reliability": cashflow_reliability,
        "risk_flags": risk_flags,
        "explanations": explanations
    }
    
    return output


def predict_batch_users(
    model: xgb.XGBRegressor,
    features: list,
    users_data: pd.DataFrame
) -> list:
    """
    Run inference pipeline for multiple users.
    
    Args:
        model: Trained XGBoost model
        features: List of feature names
        users_data: Multi-row DataFrame with user features
        
    Returns:
        List of output dictionaries (one per user)
    """
    results = []
    
    for idx in range(len(users_data)):
        user_row = users_data.iloc[[idx]]
        result = predict_single_user(model, features, user_row)
        results.append(result)
    
    return results