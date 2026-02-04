# ml_model/pipeline.py
"""
Complete inference pipeline combining model, statistics, and explainability
Enhanced with false-positive protection and conservative bias
"""

import pandas as pd
from typing import Dict, List
import xgboost as xgb

from .model import predict_probability
from .statistics import (
    compute_income_stability,
    compute_cashflow_reliability,
    generate_conservative_risk_flags,
    detect_false_positive_patterns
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
    
    Enhanced with:
    1. False-positive pattern detection
    2. Conservative probability adjustment
    3. Contextual explainability
    
    This combines:
    1. ML model prediction (business-intent probability)
    2. Deterministic statistics (income stability, cashflow reliability)
    3. Conservative risk flags (including false-positive patterns)
    4. SHAP-based explanations (with false-positive context)
    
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
    
    # 1. ML Model Prediction (with conservative bias applied)
    business_prob = predict_probability(model, features, user_data, apply_conservative_bias=True)
    
    # 2. Detect False-Positive Patterns and apply additional penalty
    fp_patterns, fp_penalty = detect_false_positive_patterns(row)
    
    if fp_patterns:
        # Apply false-positive penalty to probability
        business_prob = business_prob * (1 - fp_penalty)
        business_prob = max(0.0, business_prob)  # Ensure non-negative
    
    # 3. Deterministic Statistics
    income_stability = compute_income_stability(row)
    cashflow_reliability = compute_cashflow_reliability(row)
    risk_flags = generate_conservative_risk_flags(row)
    
    # 4. SHAP Explanations (with false-positive context)
    explanations = get_shap_explanations(model, features, user_data, include_fp_context=True)
    
    # 5. Construct output (matches contract exactly)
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
) -> List[Dict]:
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