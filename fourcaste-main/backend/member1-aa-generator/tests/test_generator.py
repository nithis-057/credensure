"""
Test Suite for AA Data Generator
Run this to verify everything works before hackathon
"""

import sys
import pandas as pd
from datetime import datetime

from aa_data_generator import AADataGenerator, generate_for_profile
from ingestion import AADataIngestion, normalize_aa_data
from config import *


class TestRunner:
    """Test runner for AA data generation system"""
    
    def __init__(self):
        self.tests_passed = 0
        self.tests_failed = 0
        self.test_results = []
    
    def run_test(self, test_name, test_func):
        """Run a single test"""
        print(f"\n{'='*60}")
        print(f"TEST: {test_name}")
        print('='*60)
        
        try:
            test_func()
            self.tests_passed += 1
            self.test_results.append((test_name, 'PASSED'))
            print(f"✅ {test_name} PASSED")
            return True
        except Exception as e:
            self.tests_failed += 1
            self.test_results.append((test_name, f'FAILED: {str(e)}'))
            print(f"❌ {test_name} FAILED: {str(e)}")
            return False
    
    def print_summary(self):
        """Print test summary"""
        print("\n" + "="*60)
        print("TEST SUMMARY")
        print("="*60)
        print(f"Total tests: {self.tests_passed + self.tests_failed}")
        print(f"Passed: {self.tests_passed}")
        print(f"Failed: {self.tests_failed}")
        print(f"Success rate: {self.tests_passed/(self.tests_passed + self.tests_failed)*100:.1f}%")
        
        if self.tests_failed > 0:
            print("\n❌ FAILED TESTS:")
            for name, result in self.test_results:
                if 'FAILED' in result:
                    print(f"  - {name}: {result}")
        else:
            print("\n✅ ALL TESTS PASSED!")
        
        print("="*60)


# TEST 1: Configuration Test
def test_configuration():
    """Test that configuration is valid"""
    assert TOTAL_USERS == 100, "Total users should be 100"
    assert sum(USER_PROFILES.values()) == 100, "Profile distribution must sum to 100"
    assert len(PROFILE_PATTERNS) == 7, "Should have 7 profiles"
    
    for profile in USER_PROFILES.keys():
        assert profile in PROFILE_PATTERNS, f"Missing pattern for {profile}"
    
    print("✓ Configuration valid")


# TEST 2: User ID Generation
def test_user_id_generation():
    """Test user ID generation"""
    generator = AADataGenerator()
    users = generator.generate_user_ids()
    
    assert len(users) == 100, f"Expected 100 users, got {len(users)}"
    
    # Check format
    for user in users[:10]:
        assert 'user_id' in user, "Missing user_id field"
        assert 'profile' in user, "Missing profile field"
        assert user['user_id'].startswith('U'), "User ID should start with U"
    
    # Check uniqueness
    user_ids = [u['user_id'] for u in users]
    assert len(user_ids) == len(set(user_ids)), "User IDs must be unique"
    
    print(f"✓ Generated {len(users)} unique user IDs")


# TEST 3: Data Generation
def test_data_generation():
    """Test basic data generation"""
    generator = AADataGenerator()
    df = generator.generate(num_rows=1000)
    
    assert len(df) > 0, "Generated data should not be empty"
    
    # Check required fields
    required = ['internal_user_id', 'timestamp', 'amount', 'direction', 
                'counterparty_id', 'is_merchant', 'is_upi']
    
    for field in required:
        assert field in df.columns, f"Missing required field: {field}"
    
    # Check data types
    assert df['amount'].dtype in [float, int], "Amount should be numeric"
    assert df['is_merchant'].dtype == bool, "is_merchant should be boolean"
    assert df['is_upi'].dtype == bool, "is_upi should be boolean"
    
    print(f"✓ Generated {len(df)} transactions")


# TEST 4: Profile Patterns
def test_profile_patterns():
    """Test profile-specific patterns are applied"""
    
    # Generate salaried user
    df = generate_for_profile('salaried', num_users=1)
    
    assert len(df) > 0, "Should generate transactions"
    
    # Check for salary inflows (large credits)
    credits = df[df['direction'] == 'credit']
    large_credits = credits[credits['amount'] > 30000]
    
    assert len(large_credits) > 0, "Salaried should have large salary credits"
    
    print(f"✓ Profile patterns applied correctly")


# TEST 5: Edge Case Injection
def test_edge_cases():
    """Test edge case injection"""
    generator = AADataGenerator()
    
    # Generate clean data
    clean_df = pd.DataFrame([{
        'internal_user_id': 'U001',
        'timestamp': datetime.now().isoformat(),
        'amount': 100.0,
        'direction': 'credit',
        'counterparty_id': 'C001',
        'is_merchant': False,
        'balance_after': 1000.0,
        'is_upi': True
    } for _ in range(1000)])
    
    # Inject edge cases
    dirty_df = generator.inject_edge_cases(clean_df)
    
    # Check that some changes occurred
    mislabeled = (dirty_df['is_merchant'] != clean_df['is_merchant']).sum()
    assert mislabeled > 0, "Should have mislabeled merchants"
    
    print(f"✓ Edge cases injected: {mislabeled} changes")


# TEST 6: Balance Calculation
def test_balance_calculation():
    """Test balance_after calculation"""
    generator = AADataGenerator()
    
    # Create simple test data
    test_data = pd.DataFrame([
        {'internal_user_id': 'U001', 'timestamp': '2025-01-01T10:00:00', 
         'amount': 100.0, 'direction': 'credit', 'counterparty_id': 'C1',
         'is_merchant': False, 'balance_after': 0, 'is_upi': True},
        {'internal_user_id': 'U001', 'timestamp': '2025-01-02T10:00:00', 
         'amount': 50.0, 'direction': 'debit', 'counterparty_id': 'C2',
         'is_merchant': False, 'balance_after': 0, 'is_upi': True}
    ])
    
    result = generator.calculate_balance_after(test_data)
    
    # Second transaction should have balance = starting + 100 - 50
    assert 'balance_after' in result.columns, "Should have balance_after"
    assert all(result['balance_after'] > 0), "Balances should be calculated"
    
    print(f"✓ Balance calculation working")


# TEST 7: Normalization Pipeline
def test_normalization():
    """Test normalization pipeline"""
    # Generate test data
    generator = AADataGenerator()
    raw_data = generator.generate(num_rows=500)
    
    # Add some bad data
    raw_data.loc[0, 'amount'] = -100  # Invalid amount
    raw_data.loc[1, 'direction'] = 'invalid'  # Invalid direction
    
    # Normalize
    ingestion = AADataIngestion()
    ingestion.load_data(raw_data)
    normalized = ingestion.normalize(filter_upi=False)
    
    # Check cleaned
    assert len(normalized) < len(raw_data), "Should drop invalid rows"
    assert all(normalized['amount'] > 0), "All amounts should be positive"
    assert all(normalized['direction'].isin(['credit', 'debit'])), "Directions should be valid"
    
    print(f"✓ Normalization cleaned {len(raw_data) - len(normalized)} invalid rows")


# TEST 8: UPI Filtering
def test_upi_filtering():
    """Test UPI-only filtering"""
    # Generate data
    generator = AADataGenerator()
    raw_data = generator.generate(num_rows=500)
    
    # Normalize with UPI filter
    ingestion = AADataIngestion()
    ingestion.load_data(raw_data)
    normalized = ingestion.normalize(filter_upi=True)
    
    # Check all are UPI
    assert all(normalized['is_upi'] == True), "All transactions should be UPI"
    
    upi_percentage = len(normalized) / len(raw_data) * 100
    print(f"✓ UPI filtering: {len(normalized)} UPI transactions ({upi_percentage:.1f}%)")


# TEST 9: Duplicate Removal
def test_duplicate_removal():
    """Test duplicate transaction removal"""
    # Create data with duplicates
    test_data = pd.DataFrame([
        {'internal_user_id': 'U001', 'timestamp': '2025-01-01T10:00:00', 
         'amount': 100.0, 'direction': 'credit', 'counterparty_id': 'C1',
         'is_merchant': False, 'balance_after': 1000, 'is_upi': True},
        {'internal_user_id': 'U001', 'timestamp': '2025-01-01T10:00:00', 
         'amount': 100.0, 'direction': 'credit', 'counterparty_id': 'C1',
         'is_merchant': False, 'balance_after': 1000, 'is_upi': True},  # DUPLICATE
        {'internal_user_id': 'U001', 'timestamp': '2025-01-02T10:00:00', 
         'amount': 50.0, 'direction': 'debit', 'counterparty_id': 'C2',
         'is_merchant': False, 'balance_after': 1050, 'is_upi': True}
    ])
    
    ingestion = AADataIngestion()
    ingestion.load_data(test_data)
    ingestion.remove_duplicates()
    
    assert len(ingestion.raw_data) == 2, "Should remove 1 duplicate"
    assert ingestion.validation_report['duplicates_removed'] == 1
    
    print("✓ Duplicate removal working")


# TEST 10: User Data Retrieval
def test_user_data_retrieval():
    """Test getting data for specific user"""
    generator = AADataGenerator()
    raw_data = generator.generate(num_rows=1000)
    
    ingestion = AADataIngestion()
    ingestion.load_data(raw_data)
    ingestion.normalize(filter_upi=False)
    
    # Get first user
    user_id = ingestion.normalized_data['internal_user_id'].iloc[0]
    user_data = ingestion.get_user_data(user_id)
    
    assert len(user_data) > 0, "Should retrieve user data"
    assert all(user_data['internal_user_id'] == user_id), "All rows should be for this user"
    
    print(f"✓ Retrieved {len(user_data)} transactions for {user_id}")


# TEST 11: False Positive Traps
def test_false_positive_traps():
    """Test that false positive traps are generated"""
    
    # Generate social butterfly (high entropy trap)
    sb_df = generate_for_profile('social_butterfly', num_users=1)
    
    # Should have many unique counterparties
    unique_payers = sb_df['counterparty_id'].nunique()
    assert unique_payers >= 20, f"Social butterfly should have 20+ unique payers, got {unique_payers}"
    
    # Generate rent splitter (timing trap)
    rs_df = generate_for_profile('rent_splitter', num_users=1)
    
    # Should have regular monthly inflows
    rs_df['month'] = pd.to_datetime(rs_df['timestamp']).dt.month
    monthly_credits = rs_df[rs_df['direction'] == 'credit'].groupby('month').size()
    assert len(monthly_credits) >= 3, "Rent splitter should have multi-month pattern"
    
    print("✓ False positive traps generated correctly")


# TEST 12: Schema Validation
def test_schema_validation():
    """Test schema validation"""
    # Create invalid data (missing required field)
    invalid_data = pd.DataFrame([{
        'internal_user_id': 'U001',
        'timestamp': '2025-01-01T10:00:00',
        # Missing 'amount' field
        'direction': 'credit'
    }])
    
    ingestion = AADataIngestion()
    
    try:
        ingestion.load_data(invalid_data)
        ingestion.validate_schema()
        assert False, "Should raise error for missing field"
    except ValueError as e:
        assert 'Missing required fields' in str(e)
        print("✓ Schema validation catches missing fields")


# TEST 13: Data Statistics
def test_statistics():
    """Test statistics calculation"""
    generator = AADataGenerator()
    raw_data = generator.generate(num_rows=1000)
    
    ingestion = AADataIngestion()
    ingestion.load_data(raw_data)
    ingestion.normalize(filter_upi=False)
    
    stats = ingestion.get_profile_stats()
    
    assert len(stats) > 0, "Should generate statistics"
    assert 'user_id' in stats.columns
    assert 'total_transactions' in stats.columns
    assert 'unique_counterparties' in stats.columns
    
    print(f"✓ Generated statistics for {len(stats)} users")


def run_all_tests():
    """Run all tests"""
    runner = TestRunner()
    
    print("\n" + "="*60)
    print("AA DATA GENERATOR - TEST SUITE")
    print("="*60)
    
    # Configuration tests
    runner.run_test("Configuration Validation", test_configuration)
    runner.run_test("User ID Generation", test_user_id_generation)
    
    # Generation tests
    runner.run_test("Basic Data Generation", test_data_generation)
    runner.run_test("Profile Pattern Application", test_profile_patterns)
    runner.run_test("Edge Case Injection", test_edge_cases)
    runner.run_test("Balance Calculation", test_balance_calculation)
    
    # Normalization tests
    runner.run_test("Normalization Pipeline", test_normalization)
    runner.run_test("UPI Filtering", test_upi_filtering)
    runner.run_test("Duplicate Removal", test_duplicate_removal)
    runner.run_test("Schema Validation", test_schema_validation)
    
    # Advanced tests
    runner.run_test("User Data Retrieval", test_user_data_retrieval)
    runner.run_test("False Positive Traps", test_false_positive_traps)
    runner.run_test("Statistics Generation", test_statistics)
    
    # Print summary
    runner.print_summary()
    
    return runner.tests_failed == 0


if __name__ == '__main__':
    success = run_all_tests()
    sys.exit(0 if success else 1)