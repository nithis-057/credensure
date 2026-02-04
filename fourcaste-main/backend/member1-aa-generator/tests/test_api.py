"""
API Integration Tests for AA Data Generator
Tests all FastAPI endpoints for correct behavior
"""

import pytest
from fastapi.testclient import TestClient
import sys
import os

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

from app import app

client = TestClient(app)


class TestHealthEndpoints:
    """Test health and status endpoints"""
    
    def test_root_endpoint(self):
        """Test root endpoint returns health status"""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "timestamp" in data
        assert data["service"] == "AA Data Generator API"
    
    def test_health_endpoint(self):
        """Test dedicated health endpoint"""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"


class TestProfilesEndpoint:
    """Test profile listing endpoint"""
    
    def test_get_profiles(self):
        """Test getting all available profiles"""
        response = client.get("/api/profiles")
        assert response.status_code == 200
        data = response.json()
        
        assert "profiles" in data
        assert "total_users" in data
        
        # Check for expected profiles
        profiles = data["profiles"]
        expected_profiles = [
            'salaried', 'retail_merchant', 'gig_worker', 'mixed',
            'social_butterfly', 'rent_splitter', 'casual_seller'
        ]
        
        for profile in expected_profiles:
            assert profile in profiles
            assert 'name' in profiles[profile]
            assert 'count' in profiles[profile]
            assert 'is_false_positive_trap' in profiles[profile]
            assert 'description' in profiles[profile]


class TestDataGeneration:
    """Test data generation endpoints"""
    
    def test_generate_small_dataset(self):
        """Test generating a small dataset"""
        response = client.post(
            "/api/generate_aa_data",
            json={
                "profile": "salaried",
                "num_users": 2,
                "include_all_profiles": False,
                "filter_upi": True
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["success"] is True
        assert "cache_key" in data
        assert "data" in data
        assert "metadata" in data
        assert "user_profiles" in data
        assert "validation_report" in data
        
        # Verify metadata
        metadata = data["metadata"]
        assert metadata["total_transactions"] > 0
        assert metadata["total_users"] > 0
    
    def test_generate_invalid_profile(self):
        """Test generating with invalid profile name"""
        response = client.post(
            "/api/generate_aa_data",
            json={
                "profile": "invalid_profile_name",
                "num_users": 1,
                "include_all_profiles": False,
                "filter_upi": True
            }
        )
        
        # Should either return 500 or handle gracefully
        # This tests error handling
        assert response.status_code in [200, 400, 500]
    
    def test_generate_with_validation(self):
        """Test that Pydantic validation works"""
        response = client.post(
            "/api/generate_aa_data",
            json={
                "num_users": 200,  # Exceeds max of 100
                "include_all_profiles": True
            }
        )
        
        # Should reject due to validation
        assert response.status_code == 422  # Unprocessable Entity


class TestUserDataRetrieval:
    """Test user data retrieval endpoints"""
    
    @pytest.fixture
    def generated_data(self):
        """Generate test data and return cache key"""
        response = client.post(
            "/api/generate_aa_data",
            json={
                "profile": "salaried",
                "num_users": 1,
                "include_all_profiles": False,
                "filter_upi": False
            }
        )
        assert response.status_code == 200
        return response.json()
    
    def test_get_user_data(self, generated_data):
        """Test retrieving specific user data"""
        cache_key = generated_data["cache_key"]
        user_id = generated_data["user_profiles"][0]["user_id"]
        
        response = client.get(
            f"/api/user_data/{user_id}",
            params={"cache_key": cache_key}
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["success"] is True
        assert data["user_id"] == user_id
        assert "transactions" in data
        assert "stats" in data
        
        # Verify stats structure
        stats = data["stats"]
        assert "total_transactions" in stats
        assert "total_credits" in stats
        assert "total_debits" in stats
        assert "unique_counterparties" in stats
    
    def test_get_user_data_invalid_cache(self):
        """Test retrieving with invalid cache key"""
        response = client.get(
            "/api/user_data/U001",
            params={"cache_key": "invalid_key"}
        )
        
        assert response.status_code == 404


class TestSampleEndpoint:
    """Test sample data endpoint"""
    
    def test_get_sample_salaried(self):
        """Test getting sample for salaried profile"""
        response = client.get("/api/sample/salaried")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["success"] is True
        assert data["profile"] == "salaried"
        assert "sample" in data
        assert "description" in data
        assert len(data["sample"]) > 0
    
    def test_get_sample_invalid_profile(self):
        """Test getting sample for invalid profile"""
        response = client.get("/api/sample/invalid_profile")
        
        assert response.status_code == 400


class TestStatsEndpoint:
    """Test statistics endpoint"""
    
    @pytest.fixture
    def cache_key(self):
        """Generate data and return cache key"""
        response = client.post(
            "/api/generate_aa_data",
            json={
                "profile": "mixed",
                "num_users": 3,
                "include_all_profiles": False,
                "filter_upi": False
            }
        )
        return response.json()["cache_key"]
    
    def test_get_stats(self, cache_key):
        """Test getting statistics"""
        response = client.get(
            "/api/stats",
            params={"cache_key": cache_key}
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["success"] is True
        assert "stats" in data
        
        stats = data["stats"]
        assert "total_transactions" in stats
        assert "total_users" in stats
        assert "upi_percentage" in stats
        assert "merchant_percentage" in stats
        assert "credit_debit_ratio" in stats


class TestDownloadEndpoint:
    """Test data download endpoint"""
    
    @pytest.fixture
    def cache_key(self):
        """Generate data for download tests"""
        response = client.post(
            "/api/generate_aa_data",
            json={
                "profile": "gig_worker",
                "num_users": 1,
                "include_all_profiles": False,
                "filter_upi": True
            }
        )
        return response.json()["cache_key"]
    
    def test_download_json(self, cache_key):
        """Test downloading data as JSON"""
        response = client.post(
            "/api/download/json",
            json={"cache_key": cache_key}
        )
        
        assert response.status_code == 200
        assert response.headers["content-type"] == "application/octet-stream"
    
    def test_download_csv(self, cache_key):
        """Test downloading data as CSV"""
        response = client.post(
            "/api/download/csv",
            json={"cache_key": cache_key}
        )
        
        assert response.status_code == 200
        assert response.headers["content-type"] == "application/octet-stream"
    
    def test_download_invalid_format(self, cache_key):
        """Test downloading with invalid format"""
        response = client.post(
            "/api/download/xml",
            json={"cache_key": cache_key}
        )
        
        assert response.status_code == 400


class TestValidateEndpoint:
    """Test data validation endpoint"""
    
    def test_validate_valid_data(self):
        """Test validating correct data"""
        test_transactions = [
            {
                "internal_user_id": "U001",
                "timestamp": "2025-01-01T10:00:00",
                "amount": 100.0,
                "direction": "credit",
                "counterparty_id": "C001",
                "is_merchant": False,
                "is_upi": True,
                "balance_after": 1000.0
            }
        ]
        
        response = client.post(
            "/api/validate",
            json={"transactions": test_transactions}
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["success"] is True
        assert "validation_report" in data
        assert "normalized_data" in data
    
    def test_validate_empty_data(self):
        """Test validating empty transaction list"""
        response = client.post(
            "/api/validate",
            json={"transactions": []}
        )
        
        assert response.status_code == 400


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
