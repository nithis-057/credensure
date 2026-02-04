# ml_model/data_loader.py
"""
Data loader for Member 2's behavioral profiles output.
Prepares data for ML model training and inference.
"""

import json
import os
import numpy as np
import pandas as pd
from pathlib import Path
from typing import Optional


def get_member2_data_path() -> Path:
    """Get the path to Member 2's output file."""
    # Navigate from member3-ml-intelligence to member2-behavioral-intelligence
    base_dir = Path(__file__).parent
    target_path = base_dir / '..' / 'member2-behavioral-intelligence' / 'data' / 'output' / 'user_behaviour_profiles.json'
    return target_path.resolve()


def load_member2_profiles(file_path: Optional[str] = None) -> pd.DataFrame:
    """
    Load and transform Member 2's behavioral profiles for ML consumption.
    
    Args:
        file_path: Optional custom path to profiles JSON. 
                   If None, uses default Member 2 output location.
    
    Returns:
        DataFrame with user_id index and all features as columns,
        ready for ML model training/inference.
    """
    # Determine file path
    if file_path is None:
        file_path = str(get_member2_data_path())
    
    if not os.path.exists(file_path):
        raise FileNotFoundError(
            f"Member 2 profiles not found at: {file_path}\n"
            "Has Member 2 run the pipeline? Run: python run_pipeline.py"
        )
    
    # Load JSON
    with open(file_path, 'r') as f:
        profiles = json.load(f)
    
    # Transform to DataFrame
    rows = []
    for user_id, profile_data in profiles.items():
        row = {'user_id': user_id}
        
        # Flatten features
        features = profile_data.get('features', {})
        for feature_name, value in features.items():
            row[feature_name] = value
        
        # Add cluster_id
        row['cluster_id'] = profile_data.get('cluster_id', 0)
        
        rows.append(row)
    
    df = pd.DataFrame(rows)
    
    # Clean and validate
    df = _clean_features(df)
    _validate_features(df)
    
    return df


def _clean_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Clean and handle edge cases in feature data.
    
    - Replace infinity values with max finite value
    - Replace NaN with 0 for ratio columns
    - Ensure all numeric columns are float
    """
    # Handle infinity values in inflow_outflow_ratio
    if 'inflow_outflow_ratio' in df.columns:
        # Replace inf with a large but finite value
        max_finite = df['inflow_outflow_ratio'].replace([np.inf, -np.inf], np.nan).max()
        if pd.isna(max_finite):
            max_finite = 10.0  # Default fallback
        else:
            max_finite = min(max_finite * 2, 100.0)  # Cap at reasonable value
        
        df['inflow_outflow_ratio'] = df['inflow_outflow_ratio'].replace(
            [np.inf], max_finite
        ).replace(
            [-np.inf], 0.0
        )
    
    # Fill NaN in numeric columns with 0
    numeric_cols = df.select_dtypes(include=[np.number]).columns
    df[numeric_cols] = df[numeric_cols].fillna(0)
    
    return df


def _validate_features(df: pd.DataFrame) -> None:
    """Validate that required features are present."""
    required_features = [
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
    
    missing = set(required_features) - set(df.columns)
    if missing:
        raise ValueError(f"Missing required features: {missing}")


def get_user_features(user_id: str, profiles_df: Optional[pd.DataFrame] = None) -> pd.DataFrame:
    """
    Get features for a single user, ready for prediction.
    
    Args:
        user_id: User ID (e.g., 'U001')
        profiles_df: Pre-loaded profiles DataFrame. If None, loads fresh.
    
    Returns:
        Single-row DataFrame with user features.
    """
    if profiles_df is None:
        profiles_df = load_member2_profiles()
    
    user_data = profiles_df[profiles_df['user_id'] == user_id]
    
    if len(user_data) == 0:
        raise ValueError(f"User {user_id} not found in profiles")
    
    return user_data.iloc[[0]].drop(columns=['user_id'])


def get_all_user_ids(profiles_df: Optional[pd.DataFrame] = None) -> list:
    """Get list of all user IDs."""
    if profiles_df is None:
        profiles_df = load_member2_profiles()
    
    return profiles_df['user_id'].tolist()


# Test function for quick validation
if __name__ == '__main__':
    print("Testing data loader...")
    
    try:
        df = load_member2_profiles()
        print(f"✓ Loaded {len(df)} user profiles")
        print(f"✓ Features: {list(df.columns)}")
        print(f"\nSample user (U001):")
        print(df[df['user_id'] == 'U001'].to_string())
        
        # Test single user retrieval
        user_features = get_user_features('U001')
        print(f"\n✓ Single user features shape: {user_features.shape}")
        
    except FileNotFoundError as e:
        print(f"✗ Error: {e}")
    except Exception as e:
        print(f"✗ Unexpected error: {e}")
        raise
