# unified_pipeline.py
"""
Unified Pipeline: Orchestrates Member 1 → 2 → 3 into a single /analyze endpoint.
This module handles the full flow from raw AA transactions to ML predictions.

Expected by Member 4 React Frontend:
- POST /analyze with FormData containing aa.json file
- Returns JSON array of user analysis results
"""

import os
import sys
import json
import pickle
import numpy as np
import pandas as pd
from pathlib import Path
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from collections import defaultdict
import math

# Paths
BASE_DIR = Path(__file__).parent
MEMBER2_DIR = BASE_DIR / '..' / 'member2-behavioral-intelligence'
MEMBER3_DIR = BASE_DIR / '..' / 'member3-ml-intelligence'
MODEL_PATH = MEMBER3_DIR / 'models' / 'business_intent_model.pkl'


# ============ MEMBER 2 LOGIC: Feature Engineering ============

def extract_behavioral_features(transactions_df: pd.DataFrame) -> pd.DataFrame:
    """
    Extract behavioral features from raw transactions.
    Replicates Member 2's feature engineering logic.
    
    Input: DataFrame with columns [user_id, timestamp, amount, direction, counterparty_id, is_merchant]
    Output: DataFrame with one row per user, containing 10 behavioral features + cluster_id
    """
    features_list = []
    
    # Handle timestamp parsing
    if 'timestamp' in transactions_df.columns:
        transactions_df['timestamp'] = pd.to_datetime(transactions_df['timestamp'])
    
    for user_id, user_txns in transactions_df.groupby('internal_user_id'):
        credits = user_txns[user_txns['direction'] == 'credit']
        debits = user_txns[user_txns['direction'] == 'debit']
        
        # Feature calculations
        active_days = user_txns['timestamp'].dt.date.nunique() or 1
        
        # 1. avg_unique_payers: Mean distinct payers per active day
        unique_payers_per_day = credits.groupby(credits['timestamp'].dt.date)['counterparty_id'].nunique()
        avg_unique_payers = unique_payers_per_day.mean() if len(unique_payers_per_day) > 0 else 0
        
        # 2. payer_entropy: Shannon entropy of income sources
        if len(credits) > 0:
            payer_counts = credits['counterparty_id'].value_counts(normalize=True)
            payer_entropy = -sum(p * np.log2(p) for p in payer_counts if p > 0)
        else:
            payer_entropy = 0
        
        # 3. credit_frequency: Credits per day ratio
        total_days = (user_txns['timestamp'].max() - user_txns['timestamp'].min()).days or 1
        credit_frequency = len(credits) / max(total_days, 1)
        
        # 4. weekday_activity_ratio
        if len(credits) > 0:
            weekday_credits = credits[credits['timestamp'].dt.dayofweek < 5]
            weekday_activity_ratio = len(weekday_credits) / len(credits)
        else:
            weekday_activity_ratio = 0.5
        
        # 5. weekend_activity_ratio
        weekend_activity_ratio = 1 - weekday_activity_ratio
        
        # 6. time_of_day_variance
        if len(user_txns) > 1:
            hours = user_txns['timestamp'].dt.hour
            time_of_day_variance = hours.var() if len(hours) > 1 else 0
        else:
            time_of_day_variance = 0
        
        # 7. median_retention_time (hours between credit and next debit)
        if len(credits) > 0 and len(debits) > 0:
            retention_times = []
            for _, credit in credits.iterrows():
                later_debits = debits[debits['timestamp'] > credit['timestamp']]
                if len(later_debits) > 0:
                    next_debit = later_debits.iloc[0]
                    retention = (next_debit['timestamp'] - credit['timestamp']).total_seconds() / 3600
                    retention_times.append(retention)
            median_retention_time = np.median(retention_times) if retention_times else 24
        else:
            median_retention_time = 24
        
        # 8. inflow_outflow_ratio
        total_credits = credits['amount'].sum() if len(credits) > 0 else 0
        total_debits = debits['amount'].sum() if len(debits) > 0 else 1
        inflow_outflow_ratio = total_credits / max(total_debits, 1)
        
        # 9. merchant_txn_ratio
        if len(credits) > 0 and 'is_merchant' in user_txns.columns:
            merchant_credits = credits[credits['is_merchant'] == True]
            merchant_txn_ratio = len(merchant_credits) / len(credits)
        else:
            merchant_txn_ratio = 0.3
        
        # 10. income_cv (Coefficient of Variation)
        if len(credits) > 1:
            daily_income = credits.groupby(credits['timestamp'].dt.date)['amount'].sum()
            income_cv = daily_income.std() / max(daily_income.mean(), 1)
        else:
            income_cv = 0.5
        
        features_list.append({
            'user_id': user_id,
            'avg_unique_payers': avg_unique_payers,
            'payer_entropy': payer_entropy,
            'credit_frequency': credit_frequency,
            'weekday_activity_ratio': weekday_activity_ratio,
            'weekend_activity_ratio': weekend_activity_ratio,
            'time_of_day_variance': time_of_day_variance,
            'median_retention_time': median_retention_time,
            'inflow_outflow_ratio': min(inflow_outflow_ratio, 10),  # Cap extreme values
            'merchant_txn_ratio': merchant_txn_ratio,
            'income_cv': income_cv,
            'cluster_id': 0,  # Simplified: assign default cluster
            # Extra fields for visuals
            'total_credits': float(total_credits),
            'total_debits': float(total_debits),
            'transaction_count': len(user_txns)
        })
    
    return pd.DataFrame(features_list)


def assign_clusters(features_df: pd.DataFrame) -> pd.DataFrame:
    """Simple rule-based clustering (mimics Member 2's K-Means)."""
    def get_cluster(row):
        if row['merchant_txn_ratio'] > 0.6 and row['inflow_outflow_ratio'] < 0.5:
            return 2  # Business-like
        elif row['income_cv'] < 0.3 and row['weekday_activity_ratio'] > 0.7:
            return 1  # Salaried
        elif row['payer_entropy'] > 4 and row['avg_unique_payers'] > 2:
            return 0  # High activity
        else:
            return 3  # Mixed
    
    features_df['cluster_id'] = features_df.apply(get_cluster, axis=1)
    return features_df


# ============ MEMBER 3 LOGIC: ML Prediction ============

def load_or_train_model(features_df: pd.DataFrame):
    """Load existing model or train new one."""
    import xgboost as xgb
    from sklearn.model_selection import train_test_split
    
    # Try to load existing model
    if MODEL_PATH.exists():
        with open(MODEL_PATH, 'rb') as f:
            data = pickle.load(f)
            return data['model'], data['features']
    
    # Train new model
    feature_cols = [col for col in features_df.columns 
                    if col not in ['user_id', 'total_credits', 'total_debits', 'transaction_count']]
    
    X = features_df[feature_cols].copy()
    
    # Generate synthetic labels
    scores = np.zeros(len(features_df))
    if 'merchant_txn_ratio' in X.columns:
        scores += np.clip(X['merchant_txn_ratio'], 0, 1) * 0.25
    if 'payer_entropy' in X.columns:
        eq = X['payer_entropy'].quantile(0.9) or 1
        scores += np.clip(X['payer_entropy'] / eq, 0, 1) * 0.15
    if 'avg_unique_payers' in X.columns:
        pq = X['avg_unique_payers'].quantile(0.9) or 1
        scores += np.clip(X['avg_unique_payers'] / pq, 0, 1) * 0.12
    
    y = np.clip(scores + np.random.normal(0, 0.03, len(scores)), 0, 1)
    
    X_train, X_val, y_train, y_val = train_test_split(X, y, test_size=0.2, random_state=42)
    
    model = xgb.XGBRegressor(
        objective='reg:squarederror', n_estimators=100, max_depth=3,
        learning_rate=0.05, random_state=42
    )
    model.fit(X_train, y_train, eval_set=[(X_val, y_val)], verbose=False)
    
    # Save model
    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(MODEL_PATH, 'wb') as f:
        pickle.dump({'model': model, 'features': feature_cols}, f)
    
    return model, feature_cols


def predict_business_intent(model, features: List[str], user_features: pd.Series) -> float:
    """Predict business intent probability for a user."""
    available = [f for f in features if f in user_features.index]
    X = user_features[available].values.reshape(1, -1)
    prob = float(model.predict(X)[0])
    prob = prob * 0.85  # Conservative bias
    return np.clip(prob, 0.0, 1.0)


# ============ OUTPUT TRANSFORMATION: Match Member 4 Schema ============

def get_archetype(cluster_id: int, merchant_ratio: float, income_cv: float) -> str:
    """Determine user archetype based on features."""
    if cluster_id == 2 or merchant_ratio > 0.6:
        return "Retail Merchant"
    elif cluster_id == 1 or income_cv < 0.3:
        return "Salaried Professional"
    elif cluster_id == 0:
        return "Gig Worker"
    else:
        return "Mixed Income"


def get_confidence_level(probability: float) -> str:
    """Convert probability to confidence level."""
    if probability >= 0.7:
        return "High"
    elif probability >= 0.4:
        return "Medium"
    else:
        return "Low"


def generate_signals(features: Dict) -> Dict[str, str]:
    """Generate human-readable signals."""
    signals = {}
    
    # Payer diversity
    if features['avg_unique_payers'] > 3:
        signals['payer_diversity'] = f"Transactions from >{int(features['avg_unique_payers']*30)} unique sources monthly."
    elif features['avg_unique_payers'] > 1.5:
        signals['payer_diversity'] = "Moderate payer diversity detected."
    else:
        signals['payer_diversity'] = "Limited payer diversity - few income sources."
    
    # Inflow cadence
    if features['weekday_activity_ratio'] > 0.8:
        signals['inflow_cadence'] = "Strong weekday patterns - likely business hours."
    elif features['credit_frequency'] > 0.8:
        signals['inflow_cadence'] = "Daily settlement patterns detected."
    else:
        signals['inflow_cadence'] = "Weekly/irregular settlement patterns."
    
    return signals


def generate_trust_badges(features: Dict, probability: float) -> Dict[str, str]:
    """Generate trust badges matching Member 4 schema."""
    # Income stability
    if features['income_cv'] < 0.3:
        income_stability = "High"
    elif features['income_cv'] < 0.6:
        income_stability = "Medium"
    else:
        income_stability = "Low"
    
    # Cash reliability
    if 0.8 <= features['inflow_outflow_ratio'] <= 1.3:
        cash_reliability = "High"
    elif 0.5 <= features['inflow_outflow_ratio'] <= 2.0:
        cash_reliability = "Med-High"
    else:
        cash_reliability = "Low"
    
    # Risk flags
    flags = []
    if features['income_cv'] > 0.7:
        flags.append("Income Volatility")
    if features['inflow_outflow_ratio'] > 3:
        flags.append("High Outflow Risk")
    if features['merchant_txn_ratio'] < 0.1 and features['payer_entropy'] > 4:
        flags.append("Potential False Positive")
    
    return {
        "income_stability": income_stability,
        "cash_reliability": cash_reliability,
        "risk_flags": ", ".join(flags) if flags else "None Detected"
    }


def generate_visuals(user_txns: pd.DataFrame) -> Dict:
    """Generate visualization data for Member 4 charts."""
    # Heatmap data (7x24 grid - day of week x hour)
    heatmap = [[0.0] * 24 for _ in range(7)]
    for _, txn in user_txns.iterrows():
        if 'timestamp' in txn and pd.notna(txn['timestamp']):
            ts = pd.to_datetime(txn['timestamp'])
            day = ts.dayofweek
            hour = ts.hour
            heatmap[day][hour] += 1
    
    # Normalize heatmap
    max_val = max(max(row) for row in heatmap) or 1
    heatmap = [[round(v / max_val, 2) for v in row] for row in heatmap]
    
    # Volume data (monthly)
    volume_data = []
    if 'timestamp' in user_txns.columns:
        user_txns['month'] = pd.to_datetime(user_txns['timestamp']).dt.strftime('%b')
        for month, group in user_txns.groupby('month'):
            credits = group[group['direction'] == 'credit']['amount'].sum()
            debits = group[group['direction'] == 'debit']['amount'].sum()
            volume_data.append({
                "month": month,
                "inflow": int(credits),
                "outflow": int(debits)
            })
    
    return {
        "heatmap_data": heatmap,
        "volume_data": volume_data[:6]  # Last 6 months
    }


# ============ MAIN PIPELINE ============

def analyze_aa_data(transactions: List[Dict]) -> List[Dict]:
    """
    Main unified pipeline function.
    
    Input: List of raw AA transactions
    Output: List of user analysis results matching Member 4 schema
    """
    # Convert to DataFrame
    df = pd.DataFrame(transactions)
    
    # Ensure required columns exist
    if 'internal_user_id' not in df.columns and 'user_id' in df.columns:
        df['internal_user_id'] = df['user_id']
    
    # Parse timestamps
    if 'timestamp' in df.columns:
        df['timestamp'] = pd.to_datetime(df['timestamp'], errors='coerce')
    
    # Ensure is_merchant column exists
    if 'is_merchant' not in df.columns:
        df['is_merchant'] = False
    
    # Step 1: Extract behavioral features (Member 2 logic)
    features_df = extract_behavioral_features(df)
    features_df = assign_clusters(features_df)
    
    # Step 2: Load/train ML model and predict (Member 3 logic)
    model, feature_cols = load_or_train_model(features_df)
    
    # Step 3: Generate output for each user
    results = []
    for _, row in features_df.iterrows():
        user_id = row['user_id']
        
        # Get user's transactions for visuals
        user_txns = df[df['internal_user_id'] == user_id]
        
        # Predict business intent
        probability = predict_business_intent(model, feature_cols, row)
        
        # Build output matching Member 4 schema
        result = {
            "user_id": user_id,
            "business_intent": int(probability * 100),  # 0-100 integer
            "archetype": get_archetype(row['cluster_id'], row['merchant_txn_ratio'], row['income_cv']),
            "confidence_level": get_confidence_level(probability),
            "signals": generate_signals(row.to_dict()),
            "trust_badges": generate_trust_badges(row.to_dict(), probability),
            "visuals": generate_visuals(user_txns)
        }
        results.append(result)
    
    return results


# ============ TEST ============

if __name__ == '__main__':
    # Test with sample data
    print("Testing unified pipeline...")
    
    sample_transactions = [
        {"internal_user_id": "U001", "timestamp": "2025-01-15 10:30:00", "amount": 5000, "direction": "credit", "counterparty_id": "C001", "is_merchant": True},
        {"internal_user_id": "U001", "timestamp": "2025-01-16 14:00:00", "amount": 2000, "direction": "debit", "counterparty_id": "C002", "is_merchant": False},
        {"internal_user_id": "U001", "timestamp": "2025-01-17 09:15:00", "amount": 3500, "direction": "credit", "counterparty_id": "C003", "is_merchant": True},
        {"internal_user_id": "U002", "timestamp": "2025-01-15 11:00:00", "amount": 50000, "direction": "credit", "counterparty_id": "C004", "is_merchant": False},
        {"internal_user_id": "U002", "timestamp": "2025-01-16 16:00:00", "amount": 45000, "direction": "debit", "counterparty_id": "C005", "is_merchant": False},
    ]
    
    results = analyze_aa_data(sample_transactions)
    print(json.dumps(results, indent=2))
