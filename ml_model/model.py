# ml_model/model.py
"""
XGBoost model training and prediction
Enhanced with conservative bias and false-positive protection
"""

import numpy as np
import pandas as pd
from typing import Tuple
import xgboost as xgb
from sklearn.model_selection import train_test_split

from .config import (
    XGBOOST_PARAMS, 
    TRAIN_TEST_SPLIT, 
    RANDOM_STATE,
    CONSERVATIVE_BIAS_FACTOR
)
from .utils import create_synthetic_labels, get_available_features


def train_business_intent_model(
    df: pd.DataFrame, 
    verbose: bool = True
) -> Tuple[xgb.XGBRegressor, list]:
    """
    Train XGBoost model to predict business-intent probability.
    Uses conservative hyperparameters to avoid over-confidence.
    
    Args:
        df: DataFrame with user-level features
        verbose: Whether to print training metrics
        
    Returns:
        Tuple of (trained model, feature names list)
    """
    # Get available features (includes optional ones if present)
    features = get_available_features(df)
    
    # Extract features
    X = df[features].copy()
    
    # Generate synthetic labels with false-positive awareness
    y = create_synthetic_labels(df)
    
    # Train/validation split
    X_train, X_val, y_train, y_val = train_test_split(
        X, y, 
        test_size=TRAIN_TEST_SPLIT, 
        random_state=RANDOM_STATE
    )
    
    # Initialize XGBoost model with conservative settings
    model = xgb.XGBRegressor(**XGBOOST_PARAMS)
    
    # Train with early stopping
    model.fit(
        X_train, y_train,
        eval_set=[(X_val, y_val)],
        verbose=False
    )
    
    # Validation metrics
    if verbose:
        y_pred = model.predict(X_val)
        
        # Apply conservative bias
        y_pred_adjusted = y_pred * CONSERVATIVE_BIAS_FACTOR
        
        rmse = np.sqrt(np.mean((y_val - y_pred)**2))
        mae = np.mean(np.abs(y_val - y_pred))
        rmse_adj = np.sqrt(np.mean((y_val - y_pred_adjusted)**2))
        
        print(f"✓ Model trained successfully")
        print(f"  Validation RMSE (raw): {rmse:.4f}")
        print(f"  Validation RMSE (conservative): {rmse_adj:.4f}")
        print(f"  Validation MAE: {mae:.4f}")
        print(f"  Conservative bias factor: {CONSERVATIVE_BIAS_FACTOR}")
    
    return model, features


def predict_probability(
    model: xgb.XGBRegressor, 
    features: list, 
    user_data: pd.DataFrame,
    apply_conservative_bias: bool = True
) -> float:
    """
    Predict business-intent probability for a single user.
    Applies conservative bias by default.
    
    Args:
        model: Trained XGBoost model
        features: List of feature names
        user_data: Single-row DataFrame with user features
        apply_conservative_bias: Whether to apply conservative adjustment
        
    Returns:
        Business-intent probability (0-1)
    """
    if len(user_data) != 1:
        raise ValueError("user_data must contain exactly one row")
    
    # Get available features from user_data
    available_features = [f for f in features if f in user_data.columns]
    
    X = user_data[available_features]
    probability = float(model.predict(X)[0])
    
    # Apply conservative bias
    if apply_conservative_bias:
        probability *= CONSERVATIVE_BIAS_FACTOR
    
    # Ensure probability is in [0, 1]
    probability = np.clip(probability, 0.0, 1.0)
    
    return probability