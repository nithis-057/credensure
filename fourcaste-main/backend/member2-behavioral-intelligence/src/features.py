# src/features.py
"""
Feature Engineering Module
Calculates 10 behavioral features from transaction data
"""

import pandas as pd
import numpy as np
from scipy.stats import entropy
from typing import Dict, Any

class FeatureEngineer:
    """Extracts behavioral features from transaction data"""
    
    def __init__(self, df: pd.DataFrame):
        """
        Initialize with transaction dataframe
        
        Args:
            df: DataFrame with columns: internal_user_id, timestamp, amount, 
                direction, counterparty_id, is_merchant, balance_after
        """
        self.df = df.copy()
        self._preprocess()
        
    def _preprocess(self):
        """Convert timestamp to datetime and extract time components"""
        self.df['timestamp'] = pd.to_datetime(self.df['timestamp'])
        self.df['date'] = self.df['timestamp'].dt.date
        self.df['hour'] = self.df['timestamp'].dt.hour
        self.df['dayofweek'] = self.df['timestamp'].dt.dayofweek  # 0=Mon, 6=Sun
        
    def calculate_all_features(self) -> pd.DataFrame:
        """
        Calculate all 10 features for each user
        
        Returns:
            DataFrame with user_id as index and 10 feature columns
        """
        features = {}
        
        # Get unique users
        users = self.df['internal_user_id'].unique()
        
        for user_id in users:
            user_df = self.df[self.df['internal_user_id'] == user_id]
            
            features[user_id] = {
                'avg_unique_payers': self._avg_unique_payers(user_df),
                'payer_entropy': self._payer_entropy(user_df),
                'credit_frequency': self._credit_frequency(user_df),
                'weekday_activity_ratio': self._weekday_activity_ratio(user_df),
                'weekend_activity_ratio': self._weekend_activity_ratio(user_df),
                'time_of_day_variance': self._time_of_day_variance(user_df),
                'median_retention_time': self._median_retention_time(user_df),
                'inflow_outflow_ratio': self._inflow_outflow_ratio(user_df),
                'merchant_txn_ratio': self._merchant_txn_ratio(user_df),
                'income_cv': self._income_cv(user_df)
            }
        
        # Convert to DataFrame
        feature_df = pd.DataFrame.from_dict(features, orient='index')
        feature_df.index.name = 'internal_user_id'
        
        return feature_df
    
    # ========== FEATURE 1: Average Unique Payers ==========
    def _avg_unique_payers(self, user_df: pd.DataFrame) -> float:
        """
        Mean number of distinct payers per active credit day
        
        Logic:
        1. Filter only credit transactions
        2. Group by date
        3. Count unique counterparties per date
        4. Take the average
        """
        credits = user_df[user_df['direction'] == 'credit']
        
        if len(credits) == 0:
            return 0.0
        
        # Group by date and count unique payers
        unique_payers_per_day = credits.groupby('date')['counterparty_id'].nunique()
        
        return unique_payers_per_day.mean()
    
    # ========== FEATURE 2: Payer Entropy ==========
    def _payer_entropy(self, user_df: pd.DataFrame) -> float:
        """
        Shannon Entropy of credit volume distribution per counterparty
        
        High entropy = money from many different sources (diverse)
        Low entropy = money from few sources (concentrated)
        
        Formula: H = -Σ(p_i * log(p_i))
        where p_i = proportion of total credits from payer i
        """
        credits = user_df[user_df['direction'] == 'credit']
        
        if len(credits) == 0:
            return 0.0
        
        # Calculate total amount from each payer
        payer_volumes = credits.groupby('counterparty_id')['amount'].sum()
        
        # Handle single payer case
        if len(payer_volumes) == 1:
            return 0.0
        
        # Calculate proportions
        proportions = payer_volumes / payer_volumes.sum()
        
        # Calculate Shannon entropy
        return entropy(proportions, base=2)
    
    # ========== FEATURE 3: Credit Frequency ==========
    def _credit_frequency(self, user_df: pd.DataFrame) -> float:
        """
        Total credits / Total number of unique days
        
        High value = receives money frequently
        """
        credits = user_df[user_df['direction'] == 'credit']
        
        if len(credits) == 0:
            return 0.0
        
        total_credits = len(credits)
        unique_days = user_df['date'].nunique()
        
        return total_credits / unique_days if unique_days > 0 else 0.0
    
    # ========== FEATURE 4: Weekday Activity Ratio ==========
    def _weekday_activity_ratio(self, user_df: pd.DataFrame) -> float:
        """
        Credits on Mon-Fri / Total credits
        
        High value = works weekdays (job-like behavior)
        """
        credits = user_df[user_df['direction'] == 'credit']
        
        if len(credits) == 0:
            return 0.0
        
        weekday_credits = credits[credits['dayofweek'] < 5]  # 0-4 = Mon-Fri
        
        return len(weekday_credits) / len(credits)
    
    # ========== FEATURE 5: Weekend Activity Ratio ==========
    def _weekend_activity_ratio(self, user_df: pd.DataFrame) -> float:
        """
        Credits on Sat-Sun / Total credits
        
        High value = works weekends (might be business)
        """
        credits = user_df[user_df['direction'] == 'credit']
        
        if len(credits) == 0:
            return 0.0
        
        weekend_credits = credits[credits['dayofweek'] >= 5]  # 5-6 = Sat-Sun
        
        return len(weekend_credits) / len(credits)
    
    # ========== FEATURE 6: Time of Day Variance ==========
    def _time_of_day_variance(self, user_df: pd.DataFrame) -> float:
        """
        Statistical variance of the hour (0-23) for credit transactions
        
        Low variance = consistent timing (e.g., salary at 9 AM)
        High variance = random timing (e.g., retail sales all day)
        """
        credits = user_df[user_df['direction'] == 'credit']
        
        if len(credits) < 2:
            return 0.0
        
        return credits['hour'].var()
    
    # ========== FEATURE 7: Median Retention Time ==========
    def _median_retention_time(self, user_df: pd.DataFrame) -> float:
        """
        Median time (in hours) between a credit and the next debit 
        of at least 50% of that credit amount
        
        Short time = spends quickly (personal use)
        Long time = holds money (might be business)
        """
        credits = user_df[user_df['direction'] == 'credit'].copy()
        debits = user_df[user_df['direction'] == 'debit'].copy()
        
        if len(credits) == 0 or len(debits) == 0:
            return 0.0
        
        retention_times = []
        
        for _, credit_row in credits.iterrows():
            credit_time = credit_row['timestamp']
            credit_amount = credit_row['amount']
            
            # Find debits after this credit that are >= 50% of credit amount
            future_debits = debits[
                (debits['timestamp'] > credit_time) & 
                (debits['amount'] >= credit_amount * 0.5)
            ]
            
            if len(future_debits) > 0:
                # Get the first matching debit
                first_debit_time = future_debits['timestamp'].min()
                
                # Calculate time difference in hours
                time_diff = (first_debit_time - credit_time).total_seconds() / 3600
                retention_times.append(time_diff)
        
        if len(retention_times) == 0:
            return 0.0
        
        return np.median(retention_times)
    
    # ========== FEATURE 8: Inflow/Outflow Ratio ==========
    def _inflow_outflow_ratio(self, user_df: pd.DataFrame) -> float:
        """
        Total Credit Amount / Total Debit Amount
        
        Ratio > 1 = earning more than spending
        Ratio < 1 = spending more than earning
        """
        total_credits = user_df[user_df['direction'] == 'credit']['amount'].sum()
        total_debits = user_df[user_df['direction'] == 'debit']['amount'].sum()
        
        if total_debits == 0:
            return np.inf if total_credits > 0 else 0.0
        
        return total_credits / total_debits
    
    # ========== FEATURE 9: Merchant Transaction Ratio ==========
    def _merchant_txn_ratio(self, user_df: pd.DataFrame) -> float:
        """
        Count of is_merchant=True credits / Total credits
        
        High value = receives from merchants (might be B2B)
        """
        credits = user_df[user_df['direction'] == 'credit']
        
        if len(credits) == 0:
            return 0.0
        
        merchant_credits = credits[credits['is_merchant'] == True]
        
        return len(merchant_credits) / len(credits)
    
    # ========== FEATURE 10: Income Coefficient of Variation ==========
    def _income_cv(self, user_df: pd.DataFrame) -> float:
        """
        Coefficient of Variation (StdDev / Mean) of daily credit totals
        
        Low CV = stable income (salary)
        High CV = variable income (gig work, business)
        """
        credits = user_df[user_df['direction'] == 'credit']
        
        if len(credits) == 0:
            return 0.0
        
        # Sum credits per day
        daily_credits = credits.groupby('date')['amount'].sum()
        
        if len(daily_credits) < 2 or daily_credits.mean() == 0:
            return 0.0
        
        cv = daily_credits.std() / daily_credits.mean()
        
        return cv


def load_transaction_data(filepath: str) -> pd.DataFrame:
    """Load transaction data from JSON file"""
    df = pd.read_json(filepath)
    return df


def save_features(feature_df: pd.DataFrame, output_path: str):
    """Save feature dataframe to CSV"""
    feature_df.to_csv(output_path)
    print(f"✅ Features saved to {output_path}")


# ========== MAIN EXECUTION ==========
if __name__ == "__main__":
    # Example usage
    print("🔧 Loading transaction data...")
    df = load_transaction_data('../data/input/transactions.json')
    
    print("📊 Calculating features...")
    engineer = FeatureEngineer(df)
    features = engineer.calculate_all_features()
    
    print("\n📈 Feature Summary:")
    print(features.describe())
    
    print("\n💾 Saving features...")
    save_features(features, '../data/output/features.csv')
    
    print("\n✅ Feature engineering complete!")