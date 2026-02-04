# ml_model/explainability.py
"""
SHAP-based explainability for XGBoost model
Enhanced with false-positive pattern awareness
"""

import numpy as np
import pandas as pd
from typing import List, Tuple
import xgboost as xgb
import shap

from .config import TOP_N_FEATURES
from .utils import format_feature_explanation
from .statistics import detect_false_positive_patterns


def get_shap_explanations(
    model: xgb.XGBRegressor,
    features: List[str],
    user_data: pd.DataFrame,
    include_fp_context: bool = True
) -> List[str]:
    """
    Generate human-readable explanations using SHAP values.
    Enhanced to contextualize false-positive patterns.
    
    Args:
        model: Trained XGBoost model
        features: List of feature names
        user_data: Single-row DataFrame with user features
        include_fp_context: Whether to add false-positive pattern context
        
    Returns:
        List of top N human-readable explanations
    """
    if len(user_data) != 1:
        raise ValueError("user_data must contain exactly one row")
    
    # Detect false-positive patterns
    fp_patterns, fp_penalty = detect_false_positive_patterns(user_data.iloc[0])
    
    # Get available features
    available_features = [f for f in features if f in user_data.columns]
    
    # Create SHAP explainer
    explainer = shap.TreeExplainer(model)
    
    # Get SHAP values for this user
    X = user_data[available_features]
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
    
    # Identify which features are involved in false-positive patterns
    fp_feature_flags = _get_fp_feature_flags(fp_patterns, available_features)
    
    # Generate human-readable explanations
    explanations = []
    for idx in top_indices:
        feature = available_features[idx]
        value = user_data[feature].iloc[0]
        shap_val = shap_vals[idx]
        
        # Mark if this feature is part of a false-positive pattern
        is_fp_flag = fp_feature_flags.get(feature, False)
        
        explanation = format_feature_explanation(feature, value, shap_val, is_fp_flag)
        explanations.append(explanation)
    
    # Add conservative context if false-positive patterns detected
    if include_fp_context and fp_patterns:
        pattern_names = [p.replace('_', ' ').title() for p in fp_patterns]
        context = f"Conservative classification applied due to: {', '.join(pattern_names)}"
        explanations.append(context)
    
    return explanations


def _get_fp_feature_flags(fp_patterns: List[str], features: List[str]) -> dict:
    """
    Identify which features are involved in false-positive patterns.
    
    Args:
        fp_patterns: List of detected false-positive pattern names
        features: List of feature names
        
    Returns:
        Dictionary mapping feature names to boolean flags
    """
    from .config import FALSE_POSITIVE_PATTERNS
    
    fp_flags = {feat: False for feat in features}
    
    for pattern_name in fp_patterns:
        if pattern_name not in FALSE_POSITIVE_PATTERNS:
            continue
        
        conditions = FALSE_POSITIVE_PATTERNS[pattern_name]['conditions']
        
        for feature_check in conditions.keys():
            # Extract feature name
            parts = feature_check.split('_')
            if parts[-1] in ['min', 'max']:
                feature = '_'.join(parts[:-1])
                if feature in fp_flags:
                    fp_flags[feature] = True
    
    return fp_flags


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