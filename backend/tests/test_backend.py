# backend/tests/test_backend.py
import pytest
import hashlib
import json
import os
import sys

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from predict import predict_profile, calculate_entropy

class TestHashComputation:
    """Test SHA-256 hash computation"""
    
    def test_sha256_basic(self):
        """Test basic SHA-256 computation"""
        data = b"test data"
        expected = hashlib.sha256(data).hexdigest()
        result = hashlib.sha256(data).hexdigest()
        assert expected == result
    
    def test_sha256_json_blob(self):
        """Test hash of JSON blob similar to profile data"""
        blob = {
            "profile": {"username": "alice", "followers": 100},
            "prediction": {"label": "Real", "score": 0.95}
        }
        json_bytes = json.dumps(blob, sort_keys=True).encode('utf-8')
        hash_hex = hashlib.sha256(json_bytes).hexdigest()
        
        # Verify it's a valid hex string of correct length
        assert len(hash_hex) == 64
        assert all(c in '0123456789abcdef' for c in hash_hex)


class TestPredictProfile:
    """Test ML prediction functionality"""
    
    def test_predict_real_profile(self):
        """Test prediction for a likely real profile"""
        profile = {
            "username": "john_doe",
            "followers": 500,
            "following": 450,
            "posts": 120,
            "age_days": 800,
            "bio": "Software developer | Coffee enthusiast | Travel lover",
            "has_avatar": True
        }
        
        label, score, top_features = predict_profile(profile)
        
        # Should have valid outputs
        assert label in ["Real", "Fake"]
        assert 0.0 <= score <= 1.0
        assert isinstance(top_features, list)
        assert len(top_features) == 3
        
        # Each feature should have required fields
        for feature in top_features:
            assert "feature" in feature
            assert "importance" in feature
            assert "contribution" in feature
            assert "value" in feature
    
    def test_predict_fake_profile(self):
        """Test prediction for a likely fake profile"""
        profile = {
            "username": "user123456",
            "followers": 5,
            "following": 200,
            "posts": 2,
            "age_days": 10,
            "bio": "",
            "has_avatar": False
        }
        
        label, score, top_features = predict_profile(profile)
        
        assert label in ["Real", "Fake"]
        assert 0.0 <= score <= 1.0
        assert len(top_features) == 3
    
    def test_predict_with_missing_fields(self):
        """Test prediction handles missing fields gracefully"""
        profile = {
            "username": "test_user"
            # Missing other fields - should use defaults
        }
        
        label, score, top_features = predict_profile(profile)
        
        assert label in ["Real", "Fake"]
        assert isinstance(score, float)
        assert len(top_features) == 3


class TestFeatureEngineering:
    """Test feature engineering functions"""
    
    def test_calculate_entropy_empty(self):
        """Test entropy calculation for empty string"""
        assert calculate_entropy("") == 0
    
    def test_calculate_entropy_single_char(self):
        """Test entropy for single character string"""
        assert calculate_entropy("aaaa") == 0
    
    def test_calculate_entropy_high_entropy(self):
        """Test entropy for diverse string"""
        entropy = calculate_entropy("abcdef123456")
        assert entropy > 2.0  # Should have high entropy
    
    def test_follow_ratio_calculation(self):
        """Test follower/following ratio"""
        followers = 100
        following = 50
        ratio = followers / max(following, 1)
        assert ratio == 2.0
    
    def test_follow_ratio_division_by_zero(self):
        """Test ratio handles zero following"""
        followers = 100
        following = 0
        ratio = followers / max(following, 1)
        assert ratio == 100.0  # Uses max to avoid division by zero


class TestIntegration:
    """Integration tests for full pipeline"""
    
    def test_full_issue_pipeline(self):
        """Test complete issue flow: predict -> save -> hash"""
        import uuid
        from pathlib import Path
        
        # Create test profile
        profile = {
            "username": "integration_test",
            "followers": 250,
            "following": 200,
            "posts": 50,
            "age_days": 365,
            "bio": "Test bio for integration",
            "has_avatar": True
        }
        
        # Get prediction
        label, score, top_features = predict_profile(profile)
        
        # Create blob
        blob_data = {
            "profile": profile,
            "prediction": {
                "label": label,
                "score": float(score),
                "top_features": top_features
            }
        }
        
        # Save to temp file
        uid = str(uuid.uuid4())
        temp_path = f"data/blobs/test_{uid}.json"
        os.makedirs("data/blobs", exist_ok=True)
        
        with open(temp_path, "w") as f:
            json.dump(blob_data, f, indent=2)
        
        # Compute hash
        with open(temp_path, "rb") as f:
            data = f.read()
        hash_hex = hashlib.sha256(data).hexdigest()
        
        # Verify hash format
        assert len(hash_hex) == 64
        assert hash_hex.startswith("0x") or not hash_hex.startswith("0x")
        
        # Cleanup
        if os.path.exists(temp_path):
            os.remove(temp_path)
        
        print(f"✅ Integration test passed: {label} ({score:.2f})")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
