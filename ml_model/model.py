# ml_model/model.py
"""
XGBoost model training and prediction
"""

import numpy as np
import pandas as pd
from typing import Tuple
import xgboost as xgb
from sklearn.model_selection import train_test_split

from .config import FEATURE_COLUMNS, XGBOOST_PARAMS, TRAIN_TEST_SPLIT, RANDOM_STATE
from .utils import create_synthetic_labels


def train_business_intent_model(df: pd.DataFrame, verbose: bool = True) -> Tuple[xgb.XGBRegressor, list]:
    """
    Train XGBoost model to predict business-intent probability.
    
    Args:
        df: DataFrame with user-level features
        verbose: Whether to print training metrics
        
    Returns:
        Tuple of (trained model, feature names list)
    """
    # Extract features
    X = df[FEATURE_COLUMNS].copy()
    
    # Generate synthetic labels
    y = create_synthetic_labels(df)
    
    # Train/validation split
    X_train, X_val, y_train, y_val = train_test_split(
        X, y, 
        test_size=TRAIN_TEST_SPLIT, 
        random_state=RANDOM_STATE
    )
    
    # Initialize XGBoost model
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
        rmse = np.sqrt(np.mean((y_val - y_pred)**2))
        mae = np.mean(np.abs(y_val - y_pred))
        print(f"✓ Model trained successfully")
        print(f"  Validation RMSE: {rmse:.4f}")
        print(f"  Validation MAE: {mae:.4f}")
    
    return model, FEATURE_COLUMNS


def predict_probability(
    model: xgb.XGBRegressor, 
    features: list, 
    user_data: pd.DataFrame
) -> float:
    """
    Predict business-intent probability for a single user.
    
    Args:
        model: Trained XGBoost model
        features: List of feature names
        user_data: Single-row DataFrame with user features
        
    Returns:
        Business-intent probability (0-1)
    """
    if len(user_data) != 1:
        raise ValueError("user_data must contain exactly one row")
    
    X = user_data[features]
    probability = float(model.predict(X)[0])
    
    # Ensure probability is in [0, 1]
    probability = np.clip(probability, 0.0, 1.0)
    
    return probability