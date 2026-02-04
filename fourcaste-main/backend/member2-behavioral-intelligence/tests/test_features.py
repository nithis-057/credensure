# tests/test_features.py
"""
Unit tests for feature engineering
"""

import pytest
import pandas as pd
import numpy as np
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from features import FeatureEngineer

@pytest.fixture
def sample_transactions():
    """Create sample transaction data for testing"""
    data = {
        'internal_user_id': ['U001'] * 10,
        'timestamp': pd.date_range('2025-01-01', periods=10, freq='D'),
        'amount': [1000, 500, 200, 300, 1000, 400, 150, 600, 200, 1000],
        'direction': ['credit', 'debit', 'debit', 'credit', 'credit', 
                      'debit', 'debit', 'credit', 'debit', 'credit'],
        'counterparty_id': ['P1', 'M1', 'M2', 'P2', 'P1', 'M3', 'M4', 'P3', 'M5', 'P1'],
        'is_merchant': [False, True, True, False, False, True, True, False, True, False],
        'balance_after': [1000, 500, 300, 600, 1600, 1200, 1050, 1650, 1450, 2450]
    }
    return pd.DataFrame(data)

def test_feature_engineer_initialization(sample_transactions):
    """Test that FeatureEngineer initializes correctly"""
    engineer = FeatureEngineer(sample_transactions)
    assert engineer.df is not None
    assert 'date' in engineer.df.columns
    assert 'hour' in engineer.df.columns

def test_avg_unique_payers(sample_transactions):
    """Test average unique payers calculation"""
    engineer = FeatureEngineer(sample_transactions)
    result = engineer._avg_unique_payers(engineer.df)
    
    # Should have credits on multiple days with different payers
    assert result > 0
    assert isinstance(result, float)

def test_payer_entropy(sample_transactions):
    """Test payer entropy calculation"""
    engineer = FeatureEngineer(sample_transactions)
    result = engineer._payer_entropy(engineer.df)
    
    # Should have some entropy since there are multiple payers
    assert result > 0
    assert isinstance(result, float)

def test_credit_frequency(sample_transactions):
    """Test credit frequency calculation"""
    engineer = FeatureEngineer(sample_transactions)
    result = engineer._credit_frequency(engineer.df)
    
    # Should be positive
    assert result > 0
    assert isinstance(result, float)

def test_inflow_outflow_ratio(sample_transactions):
    """Test inflow/outflow ratio calculation"""
    engineer = FeatureEngineer(sample_transactions)
    result = engineer._inflow_outflow_ratio(engineer.df)
    
    # Should be positive
    assert result > 0
    assert isinstance(result, float)

def test_calculate_all_features(sample_transactions):
    """Test that all features are calculated"""
    engineer = FeatureEngineer(sample_transactions)
    features = engineer.calculate_all_features()
    
    # Check shape
    assert len(features) == 1  # One user
    assert len(features.columns) == 10  # 10 features
    
    # Check all features exist
    expected_features = [
        'avg_unique_payers', 'payer_entropy', 'credit_frequency',
        'weekday_activity_ratio', 'weekend_activity_ratio',
        'time_of_day_variance', 'median_retention_time',
        'inflow_outflow_ratio', 'merchant_txn_ratio', 'income_cv'
    ]
    
    for feature in expected_features:
        assert feature in features.columns

def test_no_credits_handling():
    """Test handling when user has no credits"""
    data = {
        'internal_user_id': ['U001'] * 5,
        'timestamp': pd.date_range('2025-01-01', periods=5, freq='D'),
        'amount': [100, 200, 300, 150, 250],
        'direction': ['debit'] * 5,
        'counterparty_id': ['M1', 'M2', 'M3', 'M4', 'M5'],
        'is_merchant': [True] * 5,
        'balance_after': [900, 700, 400, 250, 0]
    }
    df = pd.DataFrame(data)
    
    engineer = FeatureEngineer(df)
    features = engineer.calculate_all_features()
    
    # Should handle gracefully without errors
    assert len(features) == 1
    assert features.loc['U001', 'credit_frequency'] == 0.0

if __name__ == "__main__":
    pytest.main([__file__, '-v'])