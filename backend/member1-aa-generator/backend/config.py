"""
Configuration file for AA Data Generator
Contains all user profiles, thresholds, and system settings
"""

import os
from datetime import datetime, timedelta

# Mockaroo API Configuration
MOCKAROO_API_KEY = os.getenv('MOCKAROO_API_KEY', 'your_api_key_here')
MOCKAROO_SCHEMA_URL = 'https://api.mockaroo.com/api/YOUR_SCHEMA_ID'

# Data Generation Settings
TOTAL_USERS = 100
TRANSACTIONS_PER_USER_MIN = 200
TRANSACTIONS_PER_USER_MAX = 300
DATE_RANGE_DAYS = 180  # 6 months

# User Profile Distribution (must sum to 100)
USER_PROFILES = {
    'salaried': 20,
    'retail_merchant': 20,
    'gig_worker': 20,
    'mixed': 20,
    'social_butterfly': 5,  # False positive trap
    'rent_splitter': 5,     # False positive trap
    'casual_seller': 10     # False positive trap
}

# Profile-Specific Transaction Patterns
PROFILE_PATTERNS = {
    'salaried': {
        'monthly_salary': True,
        'salary_range': (40000, 80000),
        'salary_day': 1,  # 1st of month
        'bill_payments': True,
        'weekend_shopping': True,
        'avg_transaction_size': (200, 2000),
        'merchant_ratio': 0.4,
        'upi_ratio': 0.75,
        'unique_payers': (5, 10)
    },
    'retail_merchant': {
        'monthly_salary': False,
        'small_frequent_inflows': True,
        'inflow_range': (50, 500),
        'inflows_per_day': (10, 30),
        'supplier_outflows': True,
        'outflow_range': (5000, 20000),
        'merchant_ratio': 0.8,
        'upi_ratio': 0.9,
        'unique_payers': (50, 150)
    },
    'gig_worker': {
        'monthly_salary': False,
        'irregular_inflows': True,
        'inflow_range': (500, 5000),
        'inflows_per_week': (5, 15),
        'high_variance': True,
        'merchant_ratio': 0.3,
        'upi_ratio': 0.85,
        'unique_payers': (15, 40)
    },
    'mixed': {
        'monthly_salary': True,
        'salary_range': (30000, 50000),
        'salary_day': 1,
        'side_hustle': True,
        'side_hustle_range': (2000, 10000),
        'avg_transaction_size': (300, 3000),
        'merchant_ratio': 0.5,
        'upi_ratio': 0.8,
        'unique_payers': (10, 25)
    },
    'social_butterfly': {
        # FALSE POSITIVE TRAP: Looks like business but is personal
        'monthly_salary': False,
        'friend_collections': True,
        'collection_range': (50, 150),
        'collections_per_month': (20, 40),
        'merchant_ratio': 0.1,
        'upi_ratio': 0.95,
        'unique_payers': (20, 50),  # HIGH entropy
        'is_trap': True
    },
    'rent_splitter': {
        # FALSE POSITIVE TRAP: Large regular inflows from roommates
        'monthly_salary': False,
        'rent_collection': True,
        'rent_amount': (12000, 18000),
        'collection_day': 5,  # 5th of month
        'roommate_count': (2, 4),
        'merchant_ratio': 0.2,
        'upi_ratio': 0.9,
        'unique_payers': (3, 6),  # REGULAR pattern
        'is_trap': True
    },
    'casual_seller': {
        # FALSE POSITIVE TRAP: Burst of sales activity then stops
        'monthly_salary': False,
        'burst_period': (7, 14),  # days of activity
        'burst_transactions': (30, 60),
        'sale_range': (200, 1000),
        'merchant_ratio': 0.6,
        'upi_ratio': 0.85,
        'unique_payers': (20, 40),
        'is_trap': True
    }
}

# Edge Case Injection Settings
EDGE_CASE_SETTINGS = {
    'mislabeled_merchant_rate': 0.05,  # 5% of merchant flags wrong
    'misclassified_direction_rate': 0.03,  # 3% credit/debit swapped
    'salary_variance_percent': 10,  # ±10% variance in salary amount
    'negative_balance_users': 5,  # Number of users with occasional negative balance
    'outlier_transaction_rate': 0.02  # 2% outlier amounts
}

# Normalization Thresholds
NORMALIZATION_SETTINGS = {
    'min_amount': 1.0,
    'max_amount': 500000.0,
    'min_balance': -50000.0,  # Allow some overdraft
    'duplicate_time_window_seconds': 5,  # Same user, amount, time = duplicate
}

# API Settings
API_HOST = '0.0.0.0'
API_PORT = 8000
API_RELOAD = True
CORS_ORIGINS = ['http://localhost:3000', 'http://localhost:3001', 'http://localhost:5173']

# File Paths
RAW_DATA_PATH = './data/raw/'
PROCESSED_DATA_PATH = './data/processed/'
SAMPLE_DATA_PATH = './data/samples/'

# Date Helpers
def get_date_range():
    """Returns start and end date for transaction generation"""
    end_date = datetime.now()
    start_date = end_date - timedelta(days=DATE_RANGE_DAYS)
    return start_date, end_date

# Validation Rules
VALIDATION_RULES = {
    'required_fields': [
        'internal_user_id',
        'timestamp',
        'amount',
        'direction',
        'counterparty_id',
        'is_merchant',
        'is_upi'
    ],
    'optional_fields': ['balance_after'],
    'valid_directions': ['credit', 'debit'],
    'valid_user_id_pattern': r'^U\d{3}$',  # U001 to U999
}