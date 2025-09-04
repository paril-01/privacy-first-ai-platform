#!/usr/bin/env python3
"""
Test script to verify the privacy-first platform setup
"""

import sys
import os
from pathlib import Path

def test_backend():
    """Test backend imports and basic functionality"""
    print("🧪 Testing backend...")
    
    try:
        # Add backend to path
        backend_path = Path("backend")
        sys.path.insert(0, str(backend_path))
        
        # Test core imports
        from app.core.config import settings
        print("✓ Configuration loaded")
        
        from app.core.security import SecurityManager
        print("✓ Security module loaded")
        
        from app.core.database import Base, User
        print("✓ Database models loaded")
        
        from app.luminal_integration.service import LuminalService
        print("✓ Luminal integration loaded")
        
        # Test basic functionality
        security = SecurityManager()
        password_hash = security.get_password_hash("test_password")
        is_valid = security.verify_password("test_password", password_hash)
        assert is_valid, "Password verification failed"
        print("✓ Password hashing works")
        
        # Test token creation
        token = security.create_access_token({"sub": "test_user"})
        assert token, "Token creation failed"
        print("✓ JWT token creation works")
        
        print("✅ Backend tests passed!")
        return True
        
    except Exception as e:
        print(f"❌ Backend test failed: {e}")
        return False

def test_mobile():
    """Test mobile app structure"""
    print("\n📱 Testing mobile app...")
    
    mobile_dir = Path("mobile")
    if not mobile_dir.exists():
        print("⚠️  Mobile directory not found")
        return False
    
    # Check key files
    key_files = [
        "lib/main.dart",
        "lib/core/config/environment.dart",
        "lib/features/privacy/providers/privacy_provider.dart",
        "lib/features/voice_assistant/providers/voice_provider.dart",
        "lib/features/memory/providers/memory_provider.dart"
    ]
    
    missing_files = []
    for file_path in key_files:
        if not (mobile_dir / file_path).exists():
            missing_files.append(file_path)
    
    if missing_files:
        print(f"⚠️  Missing mobile files: {missing_files}")
        return False
    
    print("✓ Mobile app structure is complete")
    print("✅ Mobile tests passed!")
    return True

def test_integration():
    """Test integration between components"""
    print("\n🔗 Testing integration...")
    
    try:
        # Test that backend can be imported without errors
        backend_path = Path("backend")
        sys.path.insert(0, str(backend_path))
        
        # Test Luminal service initialization
        from app.luminal_integration.service import LuminalService
        service = LuminalService()
        print("✓ Luminal service can be instantiated")
        
        # Test basic FastAPI components
        from app.core.config import settings
        from app.core.security import SecurityManager
        print("✓ Core components work together")
        
        print("✅ Integration tests passed!")
        return True
        
    except Exception as e:
        print(f"❌ Integration test failed: {e}")
        return False

def main():
    """Run all tests"""
    print("🚀 Testing Privacy-First Platform Setup\n")
    
    results = []
    
    # Test backend
    results.append(test_backend())
    
    # Test mobile
    results.append(test_mobile())
    
    # Test integration
    results.append(test_integration())
    
    # Summary
    print(f"\n📊 Test Results:")
    print(f"✅ Passed: {sum(results)}")
    print(f"❌ Failed: {len(results) - sum(results)}")
    
    if all(results):
        print("\n🎉 All tests passed! Your privacy-first platform is ready to use.")
        print("\nNext steps:")
        print("1. cd backend && python run.py")
        print("2. Visit http://127.0.0.1:8000/docs")
        print("3. cd mobile && flutter run (if Flutter is installed)")
    else:
        print("\n⚠️  Some tests failed. Please check the errors above.")
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main())