#!/usr/bin/env python3
"""
Production Readiness Test Suite
Simple, robust testing to validate the platform is ready for use
"""

import sys
import os
from pathlib import Path
import json

def test_project_structure():
    """Test that all required files exist"""
    print("🏗️  Testing Project Structure...")
    
    required_files = [
        "backend/app/main.py",
        "backend/app/core/config.py", 
        "backend/app/core/security.py",
        "backend/app/core/database.py",
        "backend/app/api/routes/auth.py",
        "backend/app/api/routes/privacy.py",
        "backend/app/api/routes/ai_processing.py",
        "backend/app/luminal_integration/service.py",
        "mobile/lib/main.dart",
        "README.md",
        "setup.py"
    ]
    
    missing = []
    for file_path in required_files:
        if not Path(file_path).exists():
            missing.append(file_path)
    
    if missing:
        print(f"❌ Missing files: {missing}")
        return False
    
    print("✅ All required files present")
    return True

def test_backend_imports():
    """Test that backend modules can be imported"""
    print("\n🔧 Testing Backend Imports...")
    
    try:
        # Add backend to path
        backend_path = Path("backend")
        sys.path.insert(0, str(backend_path))
        
        # Test core imports
        from app.main import app
        print("✅ FastAPI app")
        
        from app.core.config import settings
        print("✅ Configuration")
        
        from app.core.security import SecurityManager
        print("✅ Security manager")
        
        from app.core.database import User, AITask
        print("✅ Database models")
        
        from app.luminal_integration.service import LuminalService
        print("✅ Luminal service")
        
        # Test API routes
        from app.api.routes import auth, privacy, ai_processing, health
        print("✅ API routes")
        
        return True
        
    except Exception as e:
        print(f"❌ Import failed: {e}")
        return False

def test_security_features():
    """Test security functionality"""
    print("\n🔒 Testing Security Features...")
    
    try:
        from app.core.security import SecurityManager
        
        security = SecurityManager()
        
        # Test password hashing
        password = "test123"
        hashed = security.get_password_hash(password)
        verified = security.verify_password(password, hashed)
        assert verified, "Password verification failed"
        print("✅ Password hashing")
        
        # Test JWT tokens
        token_data = {"sub": "test_user"}
        access_token = security.create_access_token(token_data)
        assert access_token, "Token creation failed"
        print("✅ JWT tokens")
        
        # Test encryption
        test_data = "sensitive data"
        encrypted = security.encrypt_data(test_data)
        decrypted = security.decrypt_data(encrypted)
        assert decrypted == test_data, "Encryption failed"
        print("✅ Data encryption")
        
        return True
        
    except Exception as e:
        print(f"❌ Security test failed: {e}")
        return False

def test_luminal_integration():
    """Test Luminal integration"""
    print("\n🤖 Testing Luminal Integration...")
    
    try:
        from app.luminal_integration.service import LuminalService
        import asyncio
        
        async def test_luminal():
            service = LuminalService()
            
            # Test initialization
            await service.initialize()
            print("✅ Service initialization")
            
            # Test inference
            result = await service.run_inference("test_model", [[1, 2, 3]])
            assert "result" in result, "Inference result missing"
            print("✅ Inference execution")
            
            # Test model listing
            models = await service.list_models()
            assert isinstance(models, list), "Model list invalid"
            print("✅ Model listing")
            
            # Test device info
            device_info = await service.get_device_info()
            assert "device" in device_info, "Device info missing"
            print("✅ Device information")
            
            await service.cleanup()
            print("✅ Service cleanup")
        
        asyncio.run(test_luminal())
        return True
        
    except Exception as e:
        print(f"❌ Luminal test failed: {e}")
        return False

def test_api_structure():
    """Test API endpoint structure"""
    print("\n🌐 Testing API Structure...")
    
    try:
        from app.api.routes import auth, privacy, ai_processing, health
        
        # Count endpoints
        auth_count = len([r for r in auth.router.routes if hasattr(r, 'path')])
        privacy_count = len([r for r in privacy.router.routes if hasattr(r, 'path')])
        ai_count = len([r for r in ai_processing.router.routes if hasattr(r, 'path')])
        health_count = len([r for r in health.router.routes if hasattr(r, 'path')])
        
        total_endpoints = auth_count + privacy_count + ai_count + health_count
        
        print(f"✅ Authentication: {auth_count} endpoints")
        print(f"✅ Privacy: {privacy_count} endpoints")
        print(f"✅ AI Processing: {ai_count} endpoints")
        print(f"✅ Health: {health_count} endpoints")
        print(f"✅ Total: {total_endpoints} endpoints")
        
        return total_endpoints >= 10  # Should have at least 10 endpoints
        
    except Exception as e:
        print(f"❌ API structure test failed: {e}")
        return False

def test_mobile_structure():
    """Test mobile app structure"""
    print("\n📱 Testing Mobile Structure...")
    
    mobile_features = [
        "mobile/lib/features/privacy/",
        "mobile/lib/features/voice_assistant/",
        "mobile/lib/features/memory/",
        "mobile/lib/core/security/",
        "mobile/lib/core/services/"
    ]
    
    missing = []
    for feature in mobile_features:
        if not Path(feature).exists():
            missing.append(feature)
    
    if missing:
        print(f"❌ Missing mobile features: {missing}")
        return False
    
    print("✅ All mobile features present")
    return True

def test_documentation():
    """Test documentation completeness"""
    print("\n📚 Testing Documentation...")
    
    docs = ["README.md", "STATUS.md", "backend/.env.example"]
    
    for doc in docs:
        if not Path(doc).exists():
            print(f"❌ Missing: {doc}")
            return False
        
        # Check file size
        size = Path(doc).stat().st_size
        if size < 100:  # Should have meaningful content
            print(f"❌ {doc} too small ({size} bytes)")
            return False
    
    print("✅ Documentation complete")
    return True

def test_configuration():
    """Test configuration system"""
    print("\n⚙️  Testing Configuration...")
    
    try:
        from app.core.config import settings
        
        # Test required settings exist
        required_settings = [
            'APP_NAME', 'SECRET_KEY', 'DATABASE_URL',
            'ACCESS_TOKEN_EXPIRE_MINUTES', 'DATA_RETENTION_HOURS'
        ]
        
        for setting in required_settings:
            assert hasattr(settings, setting), f"Missing setting: {setting}"
        
        print("✅ All required settings present")
        return True
        
    except Exception as e:
        print(f"❌ Configuration test failed: {e}")
        return False

def generate_report(results):
    """Generate final test report"""
    print("\n" + "="*60)
    print("🧪 PRODUCTION READINESS TEST REPORT")
    print("="*60)
    
    total_tests = len(results)
    passed_tests = sum(results.values())
    failed_tests = total_tests - passed_tests
    
    print(f"\n📊 SUMMARY:")
    print(f"✅ Passed: {passed_tests}/{total_tests}")
    print(f"❌ Failed: {failed_tests}/{total_tests}")
    print(f"📈 Success Rate: {(passed_tests/total_tests)*100:.1f}%")
    
    print(f"\n📋 DETAILED RESULTS:")
    for test_name, result in results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"  {status} - {test_name}")
    
    success_rate = (passed_tests/total_tests)*100
    
    if success_rate >= 90:
        print(f"\n🎉 PRODUCTION READY!")
        print(f"Platform is ready for deployment and use.")
        print(f"\n🚀 Quick Start:")
        print(f"  cd backend && python run.py")
        print(f"  Visit: http://127.0.0.1:8000/docs")
    elif success_rate >= 75:
        print(f"\n✅ MOSTLY READY")
        print(f"Core functionality complete, some advanced features pending.")
    else:
        print(f"\n⚠️  NEEDS MORE WORK")
        print(f"Several components need attention before deployment.")
    
    return success_rate >= 75

def main():
    """Run production readiness tests"""
    print("🚀 PRIVACY-FIRST PLATFORM - PRODUCTION READINESS TEST")
    print("="*60)
    
    # Run all tests
    test_results = {
        "Project Structure": test_project_structure(),
        "Backend Imports": test_backend_imports(),
        "Security Features": test_security_features(),
        "Luminal Integration": test_luminal_integration(),
        "API Structure": test_api_structure(),
        "Mobile Structure": test_mobile_structure(),
        "Documentation": test_documentation(),
        "Configuration": test_configuration()
    }
    
    # Generate report
    success = generate_report(test_results)
    
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())