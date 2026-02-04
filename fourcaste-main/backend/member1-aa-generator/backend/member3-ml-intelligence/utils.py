# ml_model/utils.py
"""
Utility functions for label generation and formatting
Enhanced with false-positive awareness
"""

import numpy as np
import pandas as pd
from typing import Dict, List
from .config import SYNTHETIC_LABEL_WEIGHTS, OPTIONAL_FEATURES


def create_synthetic_labels(df: pd.DataFrame) -> np.ndarray:
    """
    Generate synthetic business-intent labels using IMPROVED heuristic rules.
    
    Changes from v1:
    - Reduced weight on entropy and frequency alone
    - Increased weight on merchant transactions and ticket size
    - Added penalty for false-positive patterns
    
    Args:
        df: DataFrame with user-level features
        
    Returns:
        Array of synthetic labels (probabilities between 0 and 1)
    """
    scores = np.zeros(len(df))
    
    # Merchant transactions - STRONGEST business signal
    if 'merchant_txn_ratio' in df.columns:
        scores += np.clip(df['merchant_txn_ratio'], 0, 1) * SYNTHETIC_LABEL_WEIGHTS['merchant_txn_ratio']
    
    # Unique payers (reduced weight)
    if 'avg_unique_payers' in df.columns:
        payers_quantile = df['avg_unique_payers'].quantile(0.9)
        if payers_quantile > 0:
            scores += np.clip(
                df['avg_unique_payers'] / payers_quantile, 0, 1
            ) * SYNTHETIC_LABEL_WEIGHTS['avg_unique_payers']
    
    # Payer entropy (reduced weight - can be misleading)
    if 'payer_entropy' in df.columns:
        entropy_quantile = df['payer_entropy'].quantile(0.9)
        if entropy_quantile > 0:
            scores += np.clip(
                df['payer_entropy'] / entropy_quantile, 0, 1
            ) * SYNTHETIC_LABEL_WEIGHTS['payer_entropy']
    
    # Credit frequency (reduced weight)
    if 'credit_frequency' in df.columns:
        freq_quantile = df['credit_frequency'].quantile(0.9)
        if freq_quantile > 0:
            scores += np.clip(
                df['credit_frequency'] / freq_quantile, 0, 1
            ) * SYNTHETIC_LABEL_WEIGHTS['credit_frequency']
    
    # Low weekend activity suggests work-related patterns
    if 'weekend_activity_ratio' in df.columns:
        scores += np.clip(
            1 - df['weekend_activity_ratio'], 0, 1
        ) * SYNTHETIC_LABEL_WEIGHTS['weekend_activity_ratio']
    
    # Balanced inflow/outflow suggests business cash management
    if 'inflow_outflow_ratio' in df.columns:
        # Optimal range: 0.9 - 1.3 (business keeps balanced books)
        optimal_ratio = 1 - np.abs(df['inflow_outflow_ratio'] - 1.1) / 2.0
        scores += np.clip(optimal_ratio, 0, 1) * SYNTHETIC_LABEL_WEIGHTS['inflow_outflow_ratio']
    
    # Retention time - businesses keep cash longer
    if 'median_retention_time' in df.columns:
        retention_quantile = df['median_retention_time'].quantile(0.8)
        if retention_quantile > 0:
            scores += np.clip(
                df['median_retention_time'] / retention_quantile, 0, 1
            ) * SYNTHETIC_LABEL_WEIGHTS['median_retention_time']
    
    # Average ticket size - larger amounts suggest business
    if 'avg_ticket_size' in df.columns:
        ticket_quantile = df['avg_ticket_size'].quantile(0.85)
        if ticket_quantile > 0:
            scores += np.clip(
                df['avg_ticket_size'] / ticket_quantile, 0, 1
            ) * SYNTHETIC_LABEL_WEIGHTS['avg_ticket_size']
    
    # PENALTY for false-positive indicators
    # High entropy + small amounts = social butterfly, NOT business
    if 'payer_entropy' in df.columns and 'avg_ticket_size' in df.columns:
        social_butterfly_penalty = (
            (df['payer_entropy'] > 3.0) & 
            (df['avg_ticket_size'] < 500)
        ).astype(float) * 0.3
        scores -= social_butterfly_penalty
    
    # High frequency + low retention = casual seller, NOT business
    if 'credit_frequency' in df.columns and 'median_retention_time' in df.columns:
        casual_seller_penalty = (
            (df['credit_frequency'] > 10) & 
            (df['median_retention_time'] < 4)
        ).astype(float) * 0.25
        scores -= casual_seller_penalty
    
    # Normalize to [0, 1] with minimal noise
    labels = np.clip(scores + np.random.normal(0, 0.03, len(scores)), 0, 1)
    
    return labels


def format_feature_explanation(
    feature: str, 
    value: float, 
    shap_value: float,
    is_false_positive_flag: bool = False
) -> str:
    """
    Convert SHAP feature contribution to human-readable text.
    Enhanced with false-positive awareness.
    
    Args:
        feature: Feature name
        value: Feature value
        shap_value: SHAP contribution value
        is_false_positive_flag: Whether this feature triggered a false-positive pattern
        
    Returns:
        Human-readable explanation string
    """
    direction = "increases" if shap_value > 0 else "decreases"
    
    # Add conservative context for false-positive patterns
    fp_context = " (flagged as potential personal activity)" if is_false_positive_flag else ""
    
    explanations_map = {
        'avg_unique_payers': f"Average unique payers ({value:.1f}) {direction} business probability{fp_context}",
        'payer_entropy': f"Payer diversity (entropy: {value:.2f}) {direction} business probability{fp_context}",
        'credit_frequency': f"Credit transaction frequency ({value:.1f}) {direction} business probability{fp_context}",
        'weekday_activity_ratio': f"Weekday activity ratio ({value:.2f}) {direction} business probability",
        'weekend_activity_ratio': f"Weekend activity ratio ({value:.2f}) {direction} business probability",
        'time_of_day_variance': f"Transaction timing variance ({value:.2f}) {direction} business probability",
        'median_retention_time': f"Median cash retention ({value:.1f} days) {direction} business probability{fp_context}",
        'inflow_outflow_ratio': f"Inflow/outflow ratio ({value:.2f}) {direction} business probability",
        'merchant_txn_ratio': f"Merchant transaction ratio ({value:.2f}) {direction} business probability",
        'income_cv': f"Income variability (CV: {value:.2f}) {direction} business probability",
        'cluster_id': f"Transaction pattern cluster ({int(value)}) {direction} business probability",
        'avg_ticket_size': f"Average transaction size (₹{value:.0f}) {direction} business probability{fp_context}",
        'balance_volatility': f"Balance volatility ({value:.2f}) {direction} business probability{fp_context}"
    }
    
    return explanations_map.get(
        feature, 
        f"{feature} ({value:.2f}) {direction} business probability"
    )


def generate_mock_user_data(n_samples: int = 1000, seed: int = 42) -> pd.DataFrame:
    """
    Generate mock user-level feature data for testing.
    Enhanced with realistic false-positive patterns.
    
    Args:
        n_samples: Number of users to generate
        seed: Random seed for reproducibility
        
    Returns:
        DataFrame with user-level features including optional ones
    """
    np.random.seed(seed)
    
    # Base features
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
    
    # Enhanced features
    mock_data['avg_ticket_size'] = np.random.lognormal(6, 1.2, n_samples)  # ~₹400-3000
    mock_data['balance_volatility'] = np.random.beta(2, 3, n_samples)
    
    # Inject false-positive patterns for testing (10% of samples)
    n_fp = int(n_samples * 0.1)
    
    # Social Butterfly pattern
    social_idx = np.random.choice(n_samples, n_fp // 3, replace=False)
    mock_data.loc[social_idx, 'payer_entropy'] = np.random.uniform(3.5, 5.0, len(social_idx))
    mock_data.loc[social_idx, 'avg_ticket_size'] = np.random.uniform(100, 400, len(social_idx))
    mock_data.loc[social_idx, 'merchant_txn_ratio'] = np.random.uniform(0.05, 0.15, len(social_idx))
    
    # Rent Splitter pattern
    rent_idx = np.random.choice(
        list(set(range(n_samples)) - set(social_idx)), 
        n_fp // 3, 
        replace=False
    )
    mock_data.loc[rent_idx, 'credit_frequency'] = np.random.randint(12, 20, len(rent_idx))
    mock_data.loc[rent_idx, 'avg_unique_payers'] = np.random.uniform(2, 4, len(rent_idx))
    mock_data.loc[rent_idx, 'payer_entropy'] = np.random.uniform(0.8, 1.8, len(rent_idx))
    mock_data.loc[rent_idx, 'income_cv'] = np.random.uniform(0.1, 0.25, len(rent_idx))
    
    # Casual Seller pattern
    seller_idx = np.random.choice(
        list(set(range(n_samples)) - set(social_idx) - set(rent_idx)), 
        n_fp // 3, 
        replace=False
    )
    mock_data.loc[seller_idx, 'credit_frequency'] = np.random.randint(10, 18, len(seller_idx))
    mock_data.loc[seller_idx, 'median_retention_time'] = np.random.uniform(1, 3, len(seller_idx))
    mock_data.loc[seller_idx, 'income_cv'] = np.random.uniform(0.7, 1.2, len(seller_idx))
    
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
    
    # Check for NaN values in required columns
    nan_cols = df[FEATURE_COLUMNS].columns[df[FEATURE_COLUMNS].isna().any()].tolist()
    if nan_cols:
        raise ValueError(f"NaN values found in columns: {nan_cols}")
    
    return True


def get_available_features(df: pd.DataFrame) -> List[str]:
    """
    Get list of available features from DataFrame.
    Includes optional features if present.
    
    Args:
        df: Input DataFrame
        
    Returns:
        List of available feature names
    """
    from .config import FEATURE_COLUMNS, OPTIONAL_FEATURES
    
    features = FEATURE_COLUMNS.copy()
    for opt_feat in OPTIONAL_FEATURES:
        if opt_feat in df.columns:
            features.append(opt_feat)
    
    return features