# ml_model/utils.py
"""
Utility functions for label generation and formatting
"""

import numpy as np
import pandas as pd
from typing import Dict
from .config import SYNTHETIC_LABEL_WEIGHTS


def create_synthetic_labels(df: pd.DataFrame) -> np.ndarray:
    """
    Generate synthetic business-intent labels using heuristic rules.
    Higher probability for patterns suggesting business/commercial activity.
    
    Args:
        df: DataFrame with user-level features
        
    Returns:
        Array of synthetic labels (probabilities between 0 and 1)
    """
    scores = np.zeros(len(df))
    
    # High unique payers suggests business receipts
    if 'avg_unique_payers' in df.columns:
        payers_quantile = df['avg_unique_payers'].quantile(0.9)
        if payers_quantile > 0:
            scores += np.clip(
                df['avg_unique_payers'] / payers_quantile, 0, 1
            ) * SYNTHETIC_LABEL_WEIGHTS['avg_unique_payers']
    
    # High payer entropy indicates diverse income sources
    if 'payer_entropy' in df.columns:
        entropy_quantile = df['payer_entropy'].quantile(0.9)
        if entropy_quantile > 0:
            scores += np.clip(
                df['payer_entropy'] / entropy_quantile, 0, 1
            ) * SYNTHETIC_LABEL_WEIGHTS['payer_entropy']
    
    # High credit frequency suggests business transactions
    if 'credit_frequency' in df.columns:
        freq_quantile = df['credit_frequency'].quantile(0.9)
        if freq_quantile > 0:
            scores += np.clip(
                df['credit_frequency'] / freq_quantile, 0, 1
            ) * SYNTHETIC_LABEL_WEIGHTS['credit_frequency']
    
    # Low weekend activity ratio suggests work-related patterns
    if 'weekend_activity_ratio' in df.columns:
        scores += np.clip(
            1 - df['weekend_activity_ratio'], 0, 1
        ) * SYNTHETIC_LABEL_WEIGHTS['weekend_activity_ratio']
    
    # High merchant transaction ratio indicates business expenses
    if 'merchant_txn_ratio' in df.columns:
        scores += np.clip(
            df['merchant_txn_ratio'], 0, 1
        ) * SYNTHETIC_LABEL_WEIGHTS['merchant_txn_ratio']
    
    # High inflow/outflow ratio suggests business cash management
    if 'inflow_outflow_ratio' in df.columns:
        inflow_quantile = df['inflow_outflow_ratio'].quantile(0.85)
        if inflow_quantile > 0:
            inflow_norm = np.clip(df['inflow_outflow_ratio'] / inflow_quantile, 0, 1)
            scores += inflow_norm * SYNTHETIC_LABEL_WEIGHTS['inflow_outflow_ratio']
    
    # Normalize to [0, 1] and add noise for realism
    labels = np.clip(scores + np.random.normal(0, 0.05, len(scores)), 0, 1)
    
    return labels


def format_feature_explanation(feature: str, value: float, shap_value: float) -> str:
    """
    Convert SHAP feature contribution to human-readable text.
    
    Args:
        feature: Feature name
        value: Feature value
        shap_value: SHAP contribution value
        
    Returns:
        Human-readable explanation string
    """
    direction = "increases" if shap_value > 0 else "decreases"
    
    explanations_map = {
        'avg_unique_payers': f"Average unique payers ({value:.1f}) {direction} business probability",
        'payer_entropy': f"Payer diversity (entropy: {value:.2f}) {direction} business probability",
        'credit_frequency': f"Credit transaction frequency ({value:.1f}) {direction} business probability",
        'weekday_activity_ratio': f"Weekday activity ratio ({value:.2f}) {direction} business probability",
        'weekend_activity_ratio': f"Weekend activity ratio ({value:.2f}) {direction} business probability",
        'time_of_day_variance': f"Transaction timing variance ({value:.2f}) {direction} business probability",
        'median_retention_time': f"Median cash retention ({value:.1f} days) {direction} business probability",
        'inflow_outflow_ratio': f"Inflow/outflow ratio ({value:.2f}) {direction} business probability",
        'merchant_txn_ratio': f"Merchant transaction ratio ({value:.2f}) {direction} business probability",
        'income_cv': f"Income variability (CV: {value:.2f}) {direction} business probability",
        'cluster_id': f"Transaction pattern cluster ({int(value)}) {direction} business probability"
    }
    
    return explanations_map.get(
        feature, 
        f"{feature} ({value:.2f}) {direction} business probability"
    )


def generate_mock_user_data(n_samples: int = 1000, seed: int = 42) -> pd.DataFrame:
    """
    Generate mock user-level feature data for testing.
    Matches the contract from Feature Engineering team.
    
    Args:
        n_samples: Number of users to generate
        seed: Random seed for reproducibility
        
    Returns:
        DataFrame with user-level features
    """
    np.random.seed(seed)
    
    mock_data = pd.DataFrame({
        'avg_unique_payers': np.random.gamma(2, 2, n_samples),
        'payer_entropy': np.random.beta(2, 2, n_samples) * 5,
        'credit_frequency': np.random.poisson(15, n_samples),
        'weekday_activity_ratio': np.random.beta(5, 2, n_samples),
        'weekend_activity_ratio': np.random.beta(2, 5, n_samples),
        'time_of_day_variance': np.random.gamma(2, 1.5, n_samples),
        'median_retention_time': np.random.gamma(3, 3, n_samples),
        'inflow_outflow_ratio': np.random.lognormal(0, 0.5, n_samples),
        'merchant_txn_ratio': np.random.beta(2, 3, n_samples),
        'income_cv': np.random.gamma(2, 0.2, n_samples),
        'cluster_id': np.random.randint(0, 5, n_samples)
    })
    
    return mock_data


def validate_input_data(df: pd.DataFrame) -> bool:
    """
    Validate that input DataFrame matches expected schema.
    
    Args:
        df: Input DataFrame to validate
        
    Returns:
        True if valid, raises ValueError otherwise
    """
    from .config import FEATURE_COLUMNS
    
    missing_cols = set(FEATURE_COLUMNS) - set(df.columns)
    if missing_cols:
        raise ValueError(f"Missing required columns: {missing_cols}")
    
    if len(df) == 0:
        raise ValueError("Input DataFrame is empty")
    
    # Check for NaN values
    nan_cols = df[FEATURE_COLUMNS].columns[df[FEATURE_COLUMNS].isna().any()].tolist()
    if nan_cols:
        raise ValueError(f"NaN values found in columns: {nan_cols}")
    
    return True