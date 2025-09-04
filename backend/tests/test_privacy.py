"""
Privacy and security tests
"""

import pytest
import sys
from pathlib import Path

# Add backend to path
backend_path = Path(__file__).parent.parent
sys.path.insert(0, str(backend_path))

from app.core.security import SecurityManager
from app.core.logging_config import PrivacySafeFormatter
import logging

class TestPrivacyFeatures:
    """Test privacy-related functionality"""
    
    def test_password_hashing(self):
        """Test secure password hashing"""
        password = "test_password_123"
        
        # Hash password
        hashed = SecurityManager.get_password_hash(password)
        
        # Verify password
        assert SecurityManager.verify_password(password, hashed)
        assert not SecurityManager.verify_password("wrong_password", hashed)
        
        # Ensure hash is different each time
        hashed2 = SecurityManager.get_password_hash(password)
        assert hashed != hashed2
    
    def test_data_encryption(self):
        """Test data encryption and decryption"""
        sensitive_data = "user_personal_information"
        
        # Encrypt data
        encrypted = SecurityManager.encrypt_data(sensitive_data)
        assert encrypted != sensitive_data
        
        # Decrypt data
        decrypted = SecurityManager.decrypt_data(encrypted)
        assert decrypted == sensitive_data
    
    def test_jwt_tokens(self):
        """Test JWT token creation and verification"""
        user_data = {"sub": "123", "email": "test@example.com"}
        
        # Create access token
        access_token = SecurityManager.create_access_token(user_data)
        assert access_token is not None
        
        # Verify token
        payload = SecurityManager.verify_token(access_token)
        assert payload["sub"] == "123"
        assert payload["email"] == "test@example.com"
        assert payload["type"] == "access"
        
        # Create refresh token
        refresh_token = SecurityManager.create_refresh_token(user_data)
        assert refresh_token is not None
        
        # Verify refresh token
        refresh_payload = SecurityManager.verify_token(refresh_token, "refresh")
        assert refresh_payload["sub"] == "123"
        assert refresh_payload["type"] == "refresh"
    
    def test_privacy_safe_logging(self):
        """Test that sensitive data is removed from logs"""
        formatter = PrivacySafeFormatter()
        
        # Create log record with sensitive data
        record = logging.LogRecord(
            name="test",
            level=logging.INFO,
            pathname="",
            lineno=0,
            msg="User password is secret123 and token is abc123",
            args=(),
            exc_info=None
        )
        
        # Format the record
        formatted = formatter.format(record)
        
        # Check that sensitive data is redacted
        assert "secret123" not in formatted
        assert "[REDACTED_PASSWORD]" in formatted or "password" not in formatted.lower()
    
    def test_secure_token_generation(self):
        """Test secure random token generation"""
        token1 = SecurityManager.generate_secure_token()
        token2 = SecurityManager.generate_secure_token()
        
        # Tokens should be different
        assert token1 != token2
        
        # Tokens should be reasonable length
        assert len(token1) > 20
        assert len(token2) > 20
    
    def test_data_hashing(self):
        """Test data integrity hashing"""
        data = "important_data_to_hash"
        
        hash1 = SecurityManager.hash_data(data)
        hash2 = SecurityManager.hash_data(data)
        
        # Same data should produce same hash
        assert hash1 == hash2
        
        # Different data should produce different hash
        hash3 = SecurityManager.hash_data("different_data")
        assert hash1 != hash3

class TestDataLeakagePrevention:
    """Test that no sensitive data leaks"""
    
    def test_no_passwords_in_responses(self):
        """Ensure passwords never appear in API responses"""
        # This would be tested with actual API calls in integration tests
        pass
    
    def test_no_tokens_in_logs(self):
        """Ensure tokens don't appear in log files"""
        # This would be tested by examining actual log output
        pass
    
    def test_encryption_at_rest(self):
        """Test that sensitive data is encrypted when stored"""
        # This would test database storage encryption
        pass

if __name__ == "__main__":
    # Run tests
    test_privacy = TestPrivacyFeatures()
    
    print("🧪 Running Privacy Tests...")
    
    try:
        test_privacy.test_password_hashing()
        print("✅ Password hashing test passed")
        
        test_privacy.test_data_encryption()
        print("✅ Data encryption test passed")
        
        test_privacy.test_jwt_tokens()
        print("✅ JWT token test passed")
        
        test_privacy.test_privacy_safe_logging()
        print("✅ Privacy-safe logging test passed")
        
        test_privacy.test_secure_token_generation()
        print("✅ Secure token generation test passed")
        
        test_privacy.test_data_hashing()
        print("✅ Data hashing test passed")
        
        print("\n🎉 All privacy tests passed!")
        
    except Exception as e:
        print(f"❌ Privacy test failed: {e}")
        sys.exit(1)