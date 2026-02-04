"""
Ingestion Pipeline - Normalization & Filtering
Cleans AA data and filters to UPI-only transactions
"""

import pandas as pd
import numpy as np
import json
import os
import re
from datetime import datetime
from config import *


class AADataIngestion:
    """
    Normalizes and validates AA financial data
    """
    
    def __init__(self):
        self.raw_data = None
        self.normalized_data = None
        self.validation_report = {
            'total_rows': 0,
            'valid_rows': 0,
            'dropped_rows': 0,
            'duplicates_removed': 0,
            'validation_errors': []
        }
    
    def load_data(self, data_source):
        """
        Load data from file path, DataFrame, or dict
        """
        if isinstance(data_source, str):
            # File path
            if data_source.endswith('.json'):
                with open(data_source, 'r') as f:
                    data = json.load(f)
                self.raw_data = pd.DataFrame(data)
            elif data_source.endswith('.csv'):
                self.raw_data = pd.read_csv(data_source)
            else:
                raise ValueError("Unsupported file format. Use .json or .csv")
        
        elif isinstance(data_source, pd.DataFrame):
            self.raw_data = data_source.copy()
        
        elif isinstance(data_source, list):
            self.raw_data = pd.DataFrame(data_source)
        
        else:
            raise ValueError("Invalid data source type")
        
        self.validation_report['total_rows'] = len(self.raw_data)
        print(f"📥 Loaded {len(self.raw_data)} rows")
        
        return self.raw_data
    
    def validate_schema(self):
        """
        Validate that all required fields are present
        """
        print("🔍 Validating schema...")
        
        missing_fields = []
        for field in VALIDATION_RULES['required_fields']:
            if field not in self.raw_data.columns:
                missing_fields.append(field)
        
        if missing_fields:
            error_msg = f"Missing required fields: {missing_fields}"
            self.validation_report['validation_errors'].append(error_msg)
            raise ValueError(error_msg)
        
        print("✅ Schema validation passed")
        return True
    
    def normalize_timestamps(self):
        """
        Parse and normalize timestamp field to ISO 8601 format
        """
        print("🕐 Normalizing timestamps...")
        
        df = self.raw_data.copy()
        
        try:
            # Parse to datetime
            df['timestamp'] = pd.to_datetime(df['timestamp'], errors='coerce')
            
            # Check for invalid timestamps
            invalid_count = df['timestamp'].isna().sum()
            if invalid_count > 0:
                print(f"⚠️  Found {invalid_count} invalid timestamps")
                self.validation_report['validation_errors'].append(
                    f"Invalid timestamps: {invalid_count}"
                )
                # Drop rows with invalid timestamps
                df = df.dropna(subset=['timestamp'])
            
            # Convert to ISO format string
            df['timestamp'] = df['timestamp'].dt.strftime('%Y-%m-%dT%H:%M:%S.%f')
            
            self.raw_data = df
            print(f"✅ Normalized {len(df)} timestamps")
            
        except Exception as e:
            error_msg = f"Timestamp normalization failed: {str(e)}"
            self.validation_report['validation_errors'].append(error_msg)
            raise ValueError(error_msg)
        
        return df
    
    def validate_amounts(self):
        """
        Validate and clean amount field
        """
        print("💵 Validating amounts...")
        
        df = self.raw_data.copy()
        initial_count = len(df)
        
        # Convert to float
        df['amount'] = pd.to_numeric(df['amount'], errors='coerce')
        
        # Check for invalid amounts
        invalid_mask = df['amount'].isna()
        invalid_count = invalid_mask.sum()
        
        if invalid_count > 0:
            print(f"⚠️  Found {invalid_count} invalid amounts")
            self.validation_report['validation_errors'].append(
                f"Invalid amounts: {invalid_count}"
            )
        
        # Apply thresholds
        df = df[
            (df['amount'] >= NORMALIZATION_SETTINGS['min_amount']) &
            (df['amount'] <= NORMALIZATION_SETTINGS['max_amount'])
        ]
        
        # Ensure non-negative
        df = df[df['amount'] > 0]
        
        # Round to 2 decimals
        df['amount'] = df['amount'].round(2)
        
        dropped = initial_count - len(df)
        if dropped > 0:
            print(f"⚠️  Dropped {dropped} rows with invalid amounts")
            self.validation_report['dropped_rows'] += dropped
        
        self.raw_data = df
        print(f"✅ Validated {len(df)} amounts")
        
        return df
    
    def validate_direction(self):
        """
        Validate credit/debit direction field
        """
        print("↕️  Validating direction...")
        
        df = self.raw_data.copy()
        initial_count = len(df)
        
        # Normalize to lowercase
        df['direction'] = df['direction'].str.lower().str.strip()
        
        # Check for invalid values
        valid_directions = VALIDATION_RULES['valid_directions']
        invalid_mask = ~df['direction'].isin(valid_directions)
        invalid_count = invalid_mask.sum()
        
        if invalid_count > 0:
            print(f"⚠️  Found {invalid_count} invalid directions")
            self.validation_report['validation_errors'].append(
                f"Invalid directions: {invalid_count}"
            )
            df = df[~invalid_mask]
            self.validation_report['dropped_rows'] += invalid_count
        
        self.raw_data = df
        print(f"✅ Validated {len(df)} directions")
        
        return df
    
    def validate_user_ids(self):
        """
        Validate internal_user_id format
        """
        print("🆔 Validating user IDs...")
        
        df = self.raw_data.copy()
        initial_count = len(df)
        
        # Check pattern (U001 to U999)
        pattern = VALIDATION_RULES['valid_user_id_pattern']
        valid_mask = df['internal_user_id'].str.match(pattern, na=False)
        
        invalid_count = (~valid_mask).sum()
        if invalid_count > 0:
            print(f"⚠️  Found {invalid_count} invalid user IDs")
            self.validation_report['validation_errors'].append(
                f"Invalid user IDs: {invalid_count}"
            )
            df = df[valid_mask]
            self.validation_report['dropped_rows'] += invalid_count
        
        self.raw_data = df
        print(f"✅ Validated {len(df)} user IDs")
        
        return df
    
    def validate_booleans(self):
        """
        Validate boolean fields (is_merchant, is_upi)
        """
        print("☑️  Validating boolean fields...")
        
        df = self.raw_data.copy()
        
        for field in ['is_merchant', 'is_upi']:
            # Convert to boolean
            df[field] = df[field].astype(bool)
        
        self.raw_data = df
        print("✅ Validated boolean fields")
        
        return df
    
    def validate_balance(self):
        """
        Validate balance_after field (if present)
        """
        if 'balance_after' not in self.raw_data.columns:
            print("ℹ️  balance_after field not present (optional)")
            return self.raw_data
        
        print("💰 Validating balance_after...")
        
        df = self.raw_data.copy()
        
        # Convert to float
        df['balance_after'] = pd.to_numeric(df['balance_after'], errors='coerce')
        
        # Allow negative balances up to threshold
        min_balance = NORMALIZATION_SETTINGS['min_balance']
        invalid_mask = df['balance_after'] < min_balance
        invalid_count = invalid_mask.sum()
        
        if invalid_count > 0:
            print(f"⚠️  Found {invalid_count} excessively negative balances")
            df = df[~invalid_mask]
            self.validation_report['dropped_rows'] += invalid_count
        
        # Round to 2 decimals
        df['balance_after'] = df['balance_after'].round(2)
        
        self.raw_data = df
        print(f"✅ Validated {len(df)} balances")
        
        return df
    
    def remove_duplicates(self):
        """
        Remove duplicate transactions
        Duplicate = same user, amount, timestamp within window
        """
        print("🔄 Removing duplicates...")
        
        df = self.raw_data.copy()
        initial_count = len(df)
        
        # Sort by user and timestamp
        df['timestamp_dt'] = pd.to_datetime(df['timestamp'])
        df = df.sort_values(['internal_user_id', 'timestamp_dt'])
        
        # Mark duplicates
        duplicate_mask = df.duplicated(
            subset=['internal_user_id', 'amount', 'timestamp'],
            keep='first'
        )
        
        duplicates_count = duplicate_mask.sum()
        
        if duplicates_count > 0:
            print(f"⚠️  Found {duplicates_count} duplicates")
            df = df[~duplicate_mask]
            self.validation_report['duplicates_removed'] = duplicates_count
        
        # Drop temporary column
        df = df.drop('timestamp_dt', axis=1)
        
        self.raw_data = df
        print(f"✅ Removed {duplicates_count} duplicates")
        
        return df
    
    def sort_chronologically(self):
        """
        Sort transactions by user and timestamp
        """
        print("📅 Sorting chronologically...")
        
        df = self.raw_data.copy()
        
        # Parse timestamp for sorting
        df['timestamp_dt'] = pd.to_datetime(df['timestamp'])
        df = df.sort_values(['internal_user_id', 'timestamp_dt'])
        df = df.drop('timestamp_dt', axis=1)
        df = df.reset_index(drop=True)
        
        self.raw_data = df
        print("✅ Sorted chronologically")
        
        return df
    
    def filter_upi_only(self):
        """
        Filter to only UPI transactions (is_upi = true)
        This is CRITICAL for the product
        """
        print("📱 Filtering to UPI-only transactions...")
        
        df = self.raw_data.copy()
        initial_count = len(df)
        
        # Filter
        df = df[df['is_upi'] == True]
        
        filtered_count = initial_count - len(df)
        print(f"⚠️  Filtered out {filtered_count} non-UPI transactions")
        print(f"✅ Kept {len(df)} UPI transactions ({len(df)/initial_count*100:.1f}%)")
        
        self.normalized_data = df
        
        return df
    
    def normalize(self, filter_upi=True):
        """
        Main normalization pipeline
        """
        print("=" * 60)
        print("🔧 STARTING NORMALIZATION PIPELINE")
        print("=" * 60)
        
        # Step 1: Validate schema
        print("\n[1/10] Schema validation...")
        self.validate_schema()
        
        # Step 2: Normalize timestamps
        print("\n[2/10] Timestamp normalization...")
        self.normalize_timestamps()
        
        # Step 3: Validate amounts
        print("\n[3/10] Amount validation...")
        self.validate_amounts()
        
        # Step 4: Validate direction
        print("\n[4/10] Direction validation...")
        self.validate_direction()
        
        # Step 5: Validate user IDs
        print("\n[5/10] User ID validation...")
        self.validate_user_ids()
        
        # Step 6: Validate booleans
        print("\n[6/10] Boolean validation...")
        self.validate_booleans()
        
        # Step 7: Validate balance
        print("\n[7/10] Balance validation...")
        self.validate_balance()
        
        # Step 8: Remove duplicates
        print("\n[8/10] Duplicate removal...")
        self.remove_duplicates()
        
        # Step 9: Sort
        print("\n[9/10] Chronological sorting...")
        self.sort_chronologically()
        
        # Step 10: Filter UPI (if requested)
        if filter_upi:
            print("\n[10/10] UPI filtering...")
            self.filter_upi_only()
        else:
            print("\n[10/10] Skipping UPI filter...")
            self.normalized_data = self.raw_data.copy()
        
        # Finalize
        self.validation_report['valid_rows'] = len(self.normalized_data)
        
        print("\n" + "=" * 60)
        print("✅ NORMALIZATION COMPLETE")
        print("=" * 60)
        self.print_report()
        
        return self.normalized_data
    
    def print_report(self):
        """Print validation report"""
        print("\n📊 VALIDATION REPORT")
        print("-" * 40)
        print(f"Total rows:          {self.validation_report['total_rows']:,}")
        print(f"Valid rows:          {self.validation_report['valid_rows']:,}")
        print(f"Dropped rows:        {self.validation_report['dropped_rows']:,}")
        print(f"Duplicates removed:  {self.validation_report['duplicates_removed']:,}")
        
        if self.validation_report['validation_errors']:
            print(f"\n⚠️  Validation errors:")
            for error in self.validation_report['validation_errors']:
                print(f"  - {error}")
        
        success_rate = (self.validation_report['valid_rows'] / 
                       self.validation_report['total_rows'] * 100)
        print(f"\n✅ Success rate: {success_rate:.1f}%")
        print("-" * 40)
    
    def save_normalized(self, output_path=None):
        """Save normalized data"""
        if self.normalized_data is None:
            raise ValueError("No normalized data to save. Run normalize() first.")
        
        if output_path is None:
            os.makedirs(PROCESSED_DATA_PATH, exist_ok=True)
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            output_path = os.path.join(
                PROCESSED_DATA_PATH, 
                f'normalized_aa_data_{timestamp}.json'
            )
        
        self.normalized_data.to_json(output_path, orient='records', indent=2)
        print(f"💾 Saved normalized data: {output_path}")
        
        return output_path
    
    def get_user_data(self, user_id):
        """Get normalized data for a specific user"""
        if self.normalized_data is None:
            raise ValueError("No normalized data available")
        
        user_data = self.normalized_data[
            self.normalized_data['internal_user_id'] == user_id
        ].copy()
        
        return user_data
    
    def get_profile_stats(self):
        """Get statistics per user"""
        if self.normalized_data is None:
            raise ValueError("No normalized data available")
        
        stats = []
        
        for user_id in self.normalized_data['internal_user_id'].unique():
            user_data = self.get_user_data(user_id)
            
            stats.append({
                'user_id': user_id,
                'total_transactions': len(user_data),
                'total_credits': len(user_data[user_data['direction'] == 'credit']),
                'total_debits': len(user_data[user_data['direction'] == 'debit']),
                'total_credit_amount': user_data[user_data['direction'] == 'credit']['amount'].sum(),
                'total_debit_amount': user_data[user_data['direction'] == 'debit']['amount'].sum(),
                'unique_counterparties': user_data['counterparty_id'].nunique(),
                'merchant_transactions': user_data['is_merchant'].sum(),
                'date_range_days': (
                    pd.to_datetime(user_data['timestamp'].max()) - 
                    pd.to_datetime(user_data['timestamp'].min())
                ).days
            })
        
        return pd.DataFrame(stats)


def normalize_aa_data(data_source, filter_upi=True):
    """
    Convenience function to normalize AA data
    
    Args:
        data_source: File path, DataFrame, or list of dicts
        filter_upi: Whether to filter to UPI-only transactions
    
    Returns:
        Normalized DataFrame
    """
    ingestion = AADataIngestion()
    ingestion.load_data(data_source)
    normalized = ingestion.normalize(filter_upi=filter_upi)
    
    return normalized, ingestion


if __name__ == '__main__':
    # Test normalization
    from aa_data_generator import AADataGenerator
    
    print("Generating test data...")
    generator = AADataGenerator()
    raw_data = generator.generate(num_rows=5000)
    
    print("\n" + "=" * 60)
    print("Testing normalization...")
    
    ingestion = AADataIngestion()
    ingestion.load_data(raw_data)
    normalized = ingestion.normalize(filter_upi=True)
    
    print("\n📋 Sample normalized data:")
    print(normalized.head(10))
    
    print("\n📊 User statistics:")
    stats = ingestion.get_profile_stats()
    print(stats.head(10))
    
    # Save
    output_path = ingestion.save_normalized()
    print(f"\n✅ Test complete. Saved to: {output_path}")