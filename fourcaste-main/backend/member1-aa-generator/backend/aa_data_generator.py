"""
AA Data Generator - Mockaroo Wrapper
Generates synthetic Account Aggregator-style financial data
"""

import requests
import pandas as pd
import numpy as np
import json
import os
from datetime import datetime, timedelta
from faker import Faker
import uuid
import random
from config import *

fake = Faker()

class AADataGenerator:
    """
    Generates synthetic AA financial data with realistic patterns
    """
    
    def __init__(self):
        self.users = []
        self.transactions = []
        
    def generate_user_ids(self):
        """Generate list of user IDs based on profile distribution"""
        user_ids = []
        user_counter = 1
        
        for profile, count in USER_PROFILES.items():
            for _ in range(count):
                user_id = f"U{user_counter:03d}"
                user_ids.append({
                    'user_id': user_id,
                    'profile': profile
                })
                user_counter += 1
        
        self.users = user_ids
        return user_ids
    
    # def fetch_from_mockaroo(self, num_rows=25000):
    #     """
    #     Fetch data from Mockaroo API or fallback to local generation
    #     """
    #     try:
    #         if MOCKAROO_API_KEY == 'your_api_key_here':
    #             print("⚠️  Mockaroo API key not set. Using local generation.")
    #             return self._generate_locally(num_rows)
            
    #         url = f"{MOCKAROO_SCHEMA_URL}?count={num_rows}&key={MOCKAROO_API_KEY}"
    #         response = requests.get(url, timeout=30)
            
    #         if response.status_code == 200:
    #             data = response.json()
    #             print(f"✅ Fetched {len(data)} rows from Mockaroo")
    #             return pd.DataFrame(data)
    #         else:
    #             print(f"⚠️  Mockaroo API error: {response.status_code}. Using local generation.")
    #             return self._generate_locally(num_rows)
                
    #     except Exception as e:
    #         print(f"⚠️  Mockaroo fetch failed: {e}. Using local generation.")
    #         return self._generate_locally(num_rows)
    
    def _generate_locally(self, num_rows):
        """
        Fallback: Generate synthetic data locally and distribute across 100 users
        """
        print(f"🔄 Generating {num_rows} transactions locally...")
        
        start_date, end_date = get_date_range()
        transactions = []
        
        for _ in range(num_rows):
            # FIX: Restrict user_id between 1 and 100
            user_id = f"U{random.randint(1, 100):03d}"
            timestamp = fake.date_time_between(start_date=start_date, end_date=end_date)
            
            transactions.append({
                'internal_user_id': user_id,
                'timestamp': timestamp.isoformat(),
                'amount': round(random.uniform(50, 5000), 2),
                'direction': random.choice(['credit', 'debit']),
                'counterparty_id': str(uuid.uuid4()),
                'is_merchant': random.random() < 0.3,
                'balance_after': 0.0, # Placeholder
                'is_upi': random.random() < 0.7
            })
        
        return pd.DataFrame(transactions)
    
    def apply_profile_patterns(self, df):
        """
        Apply realistic transaction patterns based on user profiles
        """
        print("🎨 Applying profile-specific patterns...")
        enhanced_transactions = []
        
        for user in self.users:
            user_id = user['user_id']
            profile = user['profile']
            pattern = PROFILE_PATTERNS[profile]
            
            user_txns = df[df['internal_user_id'] == user_id].copy()
            if len(user_txns) == 0: continue
            
            user_txns = self._apply_pattern(user_txns, profile, pattern)
            enhanced_transactions.append(user_txns)
        
        if enhanced_transactions:
            result = pd.concat(enhanced_transactions, ignore_index=True)
            return result
        return df
    
    def _apply_pattern(self, user_txns, profile, pattern):
        user_txns = user_txns.copy()
        start_date, end_date = get_date_range()
        
        if profile == 'salaried':
            salary_txns = []
            current_date = start_date.replace(day=pattern['salary_day'])
            while current_date <= end_date:
                salary_amount = random.uniform(*pattern['salary_range'])
                salary_txns.append({
                    'internal_user_id': user_txns.iloc[0]['internal_user_id'],
                    'timestamp': current_date.isoformat(),
                    'amount': round(salary_amount, 2),
                    'direction': 'credit',
                    'counterparty_id': str(uuid.uuid4()),
                    'is_merchant': True,
                    'balance_after': 0,
                    'is_upi': False
                })
                current_date += timedelta(days=30)
            user_txns = pd.concat([user_txns, pd.DataFrame(salary_txns)], ignore_index=True)

        elif profile == 'retail_merchant':
            user_txns.loc[user_txns['direction'] == 'credit', 'amount'] = \
                user_txns.loc[user_txns['direction'] == 'credit', 'amount'].apply(
                    lambda x: round(random.uniform(*pattern['inflow_range']), 2)
                )
        
        # Apply standard is_merchant logic
        if 'merchant_ratio' in pattern:
            merchant_mask = user_txns.sample(frac=pattern['merchant_ratio']).index
            user_txns.loc[merchant_mask, 'is_merchant'] = True

        return user_txns

    def calculate_balance_after(self, df):
        """
        Calculates running balance ensuring no account goes negative.
        """
        print("💰 Calculating balance_after (Positive Only Mode)...")
        df = df.copy()
        # Convert to datetime to ensure sorting works
        df['timestamp'] = pd.to_datetime(df['timestamp'], format='mixed')
        df = df.sort_values(['internal_user_id', 'timestamp'])

        def calc_user_balance(group):
            group = group.copy()
            net_change = 0
            min_dip = 0
            
            # Step 1: Find the deepest point the balance reaches
            for _, row in group.iterrows():
                if row['direction'] == 'credit':
                    net_change += row['amount']
                else:
                    net_change -= row['amount']
                if net_change < min_dip:
                    min_dip = net_change
            
            # Step 2: Set start balance to cover the dip + a buffer (min 2000 INR)
            start_bal = abs(min_dip) + random.uniform(2000, 15000)
            
            # Step 3: Compute actual running balance
            current_bal = start_bal
            balance_history = []
            for _, row in group.iterrows():
                if row['direction'] == 'credit':
                    current_bal += row['amount']
                else:
                    current_bal -= row['amount']
                balance_history.append(round(current_bal, 2))
            
            group['balance_after'] = balance_history
            return group

        df = df.groupby('internal_user_id', group_keys=False).apply(calc_user_balance)
        return df

    def generate(self, num_rows=25000):
        """ Main Pipeline """
        self.generate_user_ids()
        df = self.fetch_from_mockaroo(num_rows)
        df = self.apply_profile_patterns(df)
        # Inject noise/edge cases before balance calculation
        df = self.inject_edge_cases(df)
        df = self.calculate_balance_after(df)
        df = df.sort_values(['internal_user_id', 'timestamp']).reset_index(drop=True)
        self._save_data(df)
        return df

    def inject_edge_cases(self, df):
        """ Inject noise so the ML model has to work harder """
        df = df.copy()
        mislabel_count = int(len(df) * EDGE_CASE_SETTINGS['mislabeled_merchant_rate'])
        indices = df.sample(n=mislabel_count).index
        df.loc[indices, 'is_merchant'] = ~df.loc[indices, 'is_merchant']
        return df
    
    def _save_data(self, df):
        os.makedirs(RAW_DATA_PATH, exist_ok=True)
        timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
        full_path = os.path.join(RAW_DATA_PATH, f'aa_data_{timestamp_str}.json')
        
        # FIX: date_format='iso' keeps timestamps readable (Strings instead of Numbers)
        df.to_json(full_path, orient='records', indent=2, date_format='iso')
        print(f"💾 Saved strictly positive ISO dataset: {full_path}")

def generate_for_profile(profile, num_users=None):
    """
    Generate data for a specific profile only
    """
    if num_users is None:
        num_users = USER_PROFILES.get(profile, 10)
    
    generator = AADataGenerator()
    
    # Override user profiles to only this one
    original_profiles = USER_PROFILES.copy()
    USER_PROFILES.clear()
    USER_PROFILES[profile] = num_users
    
    try:
        df = generator.generate(num_rows=num_users * 250)
    finally:
        # Restore
        USER_PROFILES.clear()
        USER_PROFILES.update(original_profiles)
    
    return df

if __name__ == '__main__':
    generator = AADataGenerator()
    generator.generate(num_rows=25000)