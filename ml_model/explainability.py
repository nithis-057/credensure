# ml_model/explainability.py
"""
SHAP-based explainability for XGBoost model
"""

import numpy as np
import pandas as pd
from typing import List
import xgboost as xgb
import shap

from .config import TOP_N_FEATURES
from .utils import format_feature_explanation


def get_shap_explanations(
    model: xgb.XGBRegressor,
    features: List[str],
    user_data: pd.DataFrame
) -> List[str]:
    """
    Generate human-readable explanations using SHAP values.
    
    Args:
        model: Trained XGBoost model
        features: List of feature names
        user_data: Single-row DataFrame with user features
        
    Returns:
        List of top N human-readable explanations
    """
    if len(user_data) != 1:
        raise ValueError("user_data must contain exactly one row")
    
    # Create SHAP explainer
    explainer = shap.TreeExplainer(model)
    
    # Get SHAP values for this user
    X = user_data[features]
    shap_values = explainer.shap_values(X)
    
    # Handle both 1D and 2D SHAP value arrays
    if len(shap_values.shape) == 1:
        abs_shap = np.abs(shap_values)
        shap_vals = shap_values
    else:
        abs_shap = np.abs(shap_values[0])
        shap_vals = shap_values[0]
    
    # Get top N features by absolute SHAP value
    top_indices = np.argsort(abs_shap)[-TOP_N_FEATURES:][::-1]
    
    # Generate human-readable explanations
    explanations = []
    for idx in top_indices:
        feature = features[idx]
        value = user_data[feature].iloc[0]
        shap_val = shap_vals[idx]
        
        explanation = format_feature_explanation(feature, value, shap_val)
        explanations.append(explanation)
    
    return explanations


def get_feature_importance(model: xgb.XGBRegressor, features: List[str]) -> pd.DataFrame:
    """
    Get global feature importance from trained model.
    
    Args:
        model: Trained XGBoost model
        features: List of feature names
        
    Returns:
        DataFrame with features and their importance scores
    """
    importance_scores = model.feature_importances_
    
    importance_df = pd.DataFrame({
        'feature': features,
        'importance': importance_scores
    }).sort_values('importance', ascending=False)
    
    return importance_df