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
    
    def fetch_from_mockaroo(self, num_rows=25000):
        """
        Fetch data from Mockaroo API
        FALLBACK: If API fails, generate locally
        """
        try:
            if MOCKAROO_API_KEY == 'your_api_key_here':
                print("⚠️  Mockaroo API key not set. Using local generation.")
                return self._generate_locally(num_rows)
            
            url = f"{MOCKAROO_SCHEMA_URL}?count={num_rows}&key={MOCKAROO_API_KEY}"
            response = requests.get(url, timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                print(f"✅ Fetched {len(data)} rows from Mockaroo")
                return pd.DataFrame(data)
            else:
                print(f"⚠️  Mockaroo API error: {response.status_code}. Using local generation.")
                return self._generate_locally(num_rows)
                
        except Exception as e:
            print(f"⚠️  Mockaroo fetch failed: {e}. Using local generation.")
            return self._generate_locally(num_rows)
    
    def _generate_locally(self, num_rows):
        """
        Fallback: Generate synthetic data locally without Mockaroo
        """
        print(f"🔄 Generating {num_rows} transactions locally...")
        
        start_date, end_date = get_date_range()
        transactions = []
        
        # Generate random transactions
        for _ in range(num_rows):
            user_id = f"U{random.randint(1, TOTAL_USERS):03d}"
            timestamp = fake.date_time_between(start_date=start_date, end_date=end_date)
            
            transactions.append({
                'internal_user_id': user_id,
                'timestamp': timestamp.isoformat(),
                'amount': round(random.uniform(50, 50000), 2),
                'direction': random.choice(['credit', 'debit']),
                'counterparty_id': str(uuid.uuid4()),
                'is_merchant': random.random() < 0.3,
                'balance_after': round(random.uniform(1000, 100000), 2),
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
            
            # Get this user's transactions
            user_txns = df[df['internal_user_id'] == user_id].copy()
            
            if len(user_txns) == 0:
                continue
            
            # Apply profile-specific modifications
            user_txns = self._apply_pattern(user_txns, profile, pattern)
            enhanced_transactions.append(user_txns)
        
        if enhanced_transactions:
            result = pd.concat(enhanced_transactions, ignore_index=True)
            print(f"✅ Enhanced {len(result)} transactions with profile patterns")
            return result
        else:
            return df
    
    def _apply_pattern(self, user_txns, profile, pattern):
        """Apply specific pattern to user transactions"""
        
        user_txns = user_txns.copy()
        start_date, end_date = get_date_range()
        
        # SALARIED PATTERN
        if profile == 'salaried':
            # Add monthly salary credits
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
                    'is_merchant': True,  # Employer
                    'balance_after': 0,  # Will recalculate
                    'is_upi': False  # Salary via bank transfer
                })
                current_date += timedelta(days=30)
            
            user_txns = pd.concat([user_txns, pd.DataFrame(salary_txns)], ignore_index=True)
            
            # Adjust merchant ratio
            merchant_mask = user_txns.sample(frac=pattern['merchant_ratio']).index
            user_txns.loc[merchant_mask, 'is_merchant'] = True
            
        # RETAIL MERCHANT PATTERN
        elif profile == 'retail_merchant':
            # Many small credits
            user_txns.loc[user_txns['direction'] == 'credit', 'amount'] = \
                user_txns.loc[user_txns['direction'] == 'credit', 'amount'].apply(
                    lambda x: round(random.uniform(*pattern['inflow_range']), 2)
                )
            
            # Large supplier debits
            debit_mask = user_txns['direction'] == 'debit'
            supplier_mask = user_txns[debit_mask].sample(frac=0.3).index
            user_txns.loc[supplier_mask, 'amount'] = \
                user_txns.loc[supplier_mask, 'amount'].apply(
                    lambda x: round(random.uniform(*pattern['outflow_range']), 2)
                )
            
            # High merchant ratio
            user_txns['is_merchant'] = user_txns.apply(
                lambda x: random.random() < pattern['merchant_ratio'], axis=1
            )
            
        # GIG WORKER PATTERN
        elif profile == 'gig_worker':
            # Irregular, variable amounts
            user_txns['amount'] = user_txns['amount'].apply(
                lambda x: round(random.uniform(*pattern['inflow_range']), 2)
            )
            
            # High variance - inject some very large and very small
            variance_mask = user_txns.sample(frac=0.2).index
            user_txns.loc[variance_mask, 'amount'] *= random.uniform(0.3, 3.0)
            user_txns['amount'] = user_txns['amount'].round(2)
            
        # MIXED PATTERN
        elif profile == 'mixed':
            # Salary + side hustle
            salary_txns = []
            current_date = start_date.replace(day=pattern['salary_day'])
            
            while current_date <= end_date:
                # Main salary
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
                
                # Side hustle (random day)
                side_day = random.randint(10, 25)
                side_date = current_date.replace(day=side_day)
                side_amount = random.uniform(*pattern['side_hustle_range'])
                salary_txns.append({
                    'internal_user_id': user_txns.iloc[0]['internal_user_id'],
                    'timestamp': side_date.isoformat(),
                    'amount': round(side_amount, 2),
                    'direction': 'credit',
                    'counterparty_id': str(uuid.uuid4()),
                    'is_merchant': False,
                    'balance_after': 0,
                    'is_upi': True
                })
                
                current_date += timedelta(days=30)
            
            user_txns = pd.concat([user_txns, pd.DataFrame(salary_txns)], ignore_index=True)
        
        # SOCIAL BUTTERFLY (FALSE POSITIVE TRAP)
        elif profile == 'social_butterfly':
            # Many small collections from friends
            user_txns = user_txns[user_txns['direction'] == 'credit'].copy()  # Only credits
            user_txns['amount'] = user_txns['amount'].apply(
                lambda x: round(random.uniform(*pattern['collection_range']), 2)
            )
            user_txns['is_merchant'] = False  # Friends, not merchants
            user_txns['is_upi'] = True
            
            # Create high entropy - many unique counterparties
            user_txns['counterparty_id'] = [str(uuid.uuid4()) for _ in range(len(user_txns))]
        
        # RENT SPLITTER (FALSE POSITIVE TRAP)
        elif profile == 'rent_splitter':
            # Regular monthly collections from roommates
            rent_txns = []
            current_date = start_date.replace(day=pattern['collection_day'])
            roommates = [str(uuid.uuid4()) for _ in range(pattern['roommate_count'][0])]
            
            while current_date <= end_date:
                rent_per_person = random.uniform(*pattern['rent_amount']) / len(roommates)
                
                for roommate_id in roommates:
                    rent_txns.append({
                        'internal_user_id': user_txns.iloc[0]['internal_user_id'] if len(user_txns) > 0 else f"U{random.randint(1,100):03d}",
                        'timestamp': current_date.isoformat(),
                        'amount': round(rent_per_person, 2),
                        'direction': 'credit',
                        'counterparty_id': roommate_id,  # SAME roommates each month
                        'is_merchant': False,
                        'balance_after': 0,
                        'is_upi': True
                    })
                
                current_date += timedelta(days=30)
            
            user_txns = pd.concat([user_txns, pd.DataFrame(rent_txns)], ignore_index=True)
        
        # CASUAL SELLER (FALSE POSITIVE TRAP)
        elif profile == 'casual_seller':
            # Burst of activity then nothing
            burst_start = start_date + timedelta(days=random.randint(30, 90))
            burst_end = burst_start + timedelta(days=random.randint(*pattern['burst_period']))
            
            # Filter to only burst period
            user_txns['timestamp'] = pd.to_datetime(user_txns['timestamp'])
            user_txns = user_txns[
                (user_txns['timestamp'] >= burst_start) & 
                (user_txns['timestamp'] <= burst_end)
            ].copy()
            
            user_txns = user_txns[user_txns['direction'] == 'credit']  # Only sales
            user_txns['amount'] = user_txns['amount'].apply(
                lambda x: round(random.uniform(*pattern['sale_range']), 2)
            )
            user_txns['is_merchant'] = False
            user_txns['is_upi'] = True
        
        # Apply UPI ratio
        if 'upi_ratio' in pattern:
            upi_mask = user_txns.sample(frac=pattern['upi_ratio']).index
            user_txns['is_upi'] = False
            user_txns.loc[upi_mask, 'is_upi'] = True
        
        return user_txns
    
    def inject_edge_cases(self, df):
        """Inject realistic edge cases and noise"""
        print("💥 Injecting edge cases...")
        
        df = df.copy()
        
        # 1. Mislabeled merchants
        mislabel_count = int(len(df) * EDGE_CASE_SETTINGS['mislabeled_merchant_rate'])
        mislabel_indices = df.sample(n=mislabel_count).index
        df.loc[mislabel_indices, 'is_merchant'] = ~df.loc[mislabel_indices, 'is_merchant']
        
        # 2. Misclassified direction
        misclass_count = int(len(df) * EDGE_CASE_SETTINGS['misclassified_direction_rate'])
        misclass_indices = df.sample(n=misclass_count).index
        df.loc[misclass_indices, 'direction'] = df.loc[misclass_indices, 'direction'].apply(
            lambda x: 'debit' if x == 'credit' else 'credit'
        )
        
        # 3. Outlier transactions
        outlier_count = int(len(df) * EDGE_CASE_SETTINGS['outlier_transaction_rate'])
        outlier_indices = df.sample(n=outlier_count).index
        df.loc[outlier_indices, 'amount'] *= random.uniform(5, 20)
        df['amount'] = df['amount'].round(2)
        
        print(f"✅ Injected {mislabel_count + misclass_count + outlier_count} edge cases")
        return df
    
    def calculate_balance_after(self, df):
        """Calculate running balance for each user"""
        print("💰 Calculating balance_after...")
        
        df = df.copy()
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df = df.sort_values(['internal_user_id', 'timestamp'])
        
        def calc_user_balance(group):
            starting_balance = random.uniform(5000, 50000)
            group = group.copy()
            group['balance_after'] = 0.0
            
            balance = starting_balance
            for idx, row in group.iterrows():
                if row['direction'] == 'credit':
                    balance += row['amount']
                else:
                    balance -= row['amount']
                
                group.at[idx, 'balance_after'] = round(balance, 2)
            
            return group
        
        df = df.groupby('internal_user_id', group_keys=False).apply(calc_user_balance)
        
        print("✅ Balance calculated for all users")
        return df
    
    def generate(self, num_rows=25000):
        """
        Main generation pipeline
        """
        print("=" * 60)
        print("🚀 STARTING AA DATA GENERATION")
        print("=" * 60)
        
        # Step 1: Generate user IDs
        print("\n[1/7] Generating user IDs...")
        self.generate_user_ids()
        print(f"✅ Created {len(self.users)} users across {len(USER_PROFILES)} profiles")
        
        # Step 2: Fetch base data from Mockaroo (or generate locally)
        print("\n[2/7] Fetching base transaction data...")
        df = self.fetch_from_mockaroo(num_rows)
        
        # Step 3: Apply profile patterns
        print("\n[3/7] Applying profile-specific patterns...")
        df = self.apply_profile_patterns(df)
        
        # Step 4: Inject edge cases
        print("\n[4/7] Injecting edge cases...")
        df = self.inject_edge_cases(df)
        
        # Step 5: Calculate balance
        print("\n[5/7] Calculating running balance...")
        df = self.calculate_balance_after(df)
        
        # Step 6: Final cleanup
        print("\n[6/7] Final cleanup...")
        df = df.sort_values(['internal_user_id', 'timestamp']).reset_index(drop=True)
        
        # Step 7: Save
        print("\n[7/7] Saving data...")
        self._save_data(df)
        
        print("\n" + "=" * 60)
        print("✅ GENERATION COMPLETE")
        print(f"📊 Total transactions: {len(df)}")
        print(f"👥 Total users: {df['internal_user_id'].nunique()}")
        print(f"📱 UPI transactions: {df['is_upi'].sum()} ({df['is_upi'].mean()*100:.1f}%)")
        print("=" * 60)
        
        return df
    
    def _save_data(self, df):
        """Save generated data to files"""
        os.makedirs(RAW_DATA_PATH, exist_ok=True)
        os.makedirs(SAMPLE_DATA_PATH, exist_ok=True)
        
        # Save full dataset
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        full_path = os.path.join(RAW_DATA_PATH, f'aa_data_{timestamp}.json')
        df.to_json(full_path, orient='records', indent=2)
        print(f"💾 Saved full dataset: {full_path}")
        
        # Save samples per profile
        for profile in USER_PROFILES.keys():
            profile_users = [u['user_id'] for u in self.users if u['profile'] == profile]
            profile_df = df[df['internal_user_id'].isin(profile_users)]
            
            if len(profile_df) > 0:
                sample_path = os.path.join(SAMPLE_DATA_PATH, f'{profile}_sample.json')
                profile_df.head(100).to_json(sample_path, orient='records', indent=2)
                print(f"💾 Saved {profile} sample: {sample_path}")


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
    
    df = generator.generate(num_rows=num_users * 250)
    
    # Restore
    USER_PROFILES.clear()
    USER_PROFILES.update(original_profiles)
    
    return df


if __name__ == '__main__':
    # Test generation
    generator = AADataGenerator()
    df = generator.generate(num_rows=25000)
    
    print("\n📋 Sample data:")
    print(df.head(10))
    
    print("\n📊 Profile distribution:")
    for user in generator.users[:10]:
        print(f"  {user['user_id']}: {user['profile']}")