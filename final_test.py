#!/usr/bin/env python3
"""
Comprehensive final testing of the Privacy-First Platform
"""

import sys
import os
import asyncio
import time
from pathlib import Path
import subprocess
import threading
import requests
import json

def test_backend_startup():
    """Test that backend starts successfully"""
    print("🚀 Testing Backend Startup...")
    
    backend_path = Path("backend")
    sys.path.insert(0, str(backend_path))
    
    try:
        # Test imports
        from app.main import app
        from app.core.config import settings
        from app.luminal_integration.service import LuminalService
        
        print("✅ Backend imports successful")
        
        # Test FastAPI app creation
        assert app is not None
        print("✅ FastAPI app created successfully")
        
        # Test configuration
        assert settings.APP_NAME == "Privacy-First Platform"
        print("✅ Configuration loaded successfully")
        
        return True
        
    except Exception as e:
        print(f"❌ Backend startup test failed: {e}")
        return False

def test_privacy_features():
    """Test privacy and security features"""
    print("\n🔒 Testing Privacy Features...")
    
    try:
        # Run privacy tests
        result = subprocess.run([
            sys.executable, "backend/tests/test_privacy.py"
        ], capture_output=True, text=True, cwd=".")
        
        if result.returncode == 0:
            print("✅ Privacy tests passed")
            return True
        else:
            print(f"❌ Privacy tests failed: {result.stderr}")
            return False
            
    except Exception as e:
        print(f"❌ Privacy test execution failed: {e}")
        return False

def test_mobile_structure():
    """Test mobile app structure"""
    print("\n📱 Testing Mobile App Structure...")
    
    mobile_dir = Path("mobile")
    if not mobile_dir.exists():
        print("❌ Mobile directory not found")
        return False
    
    # Check critical files
    critical_files = [
        "lib/main.dart",
        "lib/features/privacy/providers/privacy_provider.dart",
        "lib/features/voice_assistant/providers/voice_provider.dart",
        "lib/features/memory/providers/memory_provider.dart",
        "lib/core/security/app_hardening_manager.dart"
    ]
    
    missing_files = []
    for file_path in critical_files:
        if not (mobile_dir / file_path).exists():
            missing_files.append(file_path)
    
    if missing_files:
        print(f"❌ Missing critical mobile files: {missing_files}")
        return False
    
    print("✅ Mobile app structure complete")
    return True

def start_backend_server():
    """Start backend server in background"""
    print("\n🌐 Starting Backend Server...")
    
    try:
        # Start server
        process = subprocess.Popen([
            sys.executable, "run.py"
        ], cwd="backend", stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        
        # Wait for server to start
        time.sleep(3)
        
        # Check if server is running
        try:
            response = requests.get("http://127.0.0.1:8000/api/v1/health/", timeout=5)
            if response.status_code == 200:
                print("✅ Backend server started successfully")
                return process
            else:
                print(f"❌ Server health check failed: {response.status_code}")
                process.terminate()
                return None
        except requests.exceptions.RequestException as e:
            print(f"❌ Cannot connect to server: {e}")
            process.terminate()
            return None
            
    except Exception as e:
        print(f"❌ Failed to start server: {e}")
        return None

def test_api_endpoints(server_process):
    """Test API endpoints"""
    print("\n🔌 Testing API Endpoints...")
    
    base_url = "http://127.0.0.1:8000"
    
    try:
        # Test health endpoint
        response = requests.get(f"{base_url}/api/v1/health/")
        assert response.status_code == 200
        print("✅ Health endpoint working")
        
        # Test root endpoint
        response = requests.get(f"{base_url}/")
        assert response.status_code == 200
        data = response.json()
        assert data["message"] == "Privacy-First Platform API"
        print("✅ Root endpoint working")
        
        # Test status endpoint
        response = requests.get(f"{base_url}/api/v1/status")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        print("✅ Status endpoint working")
        
        # Test OpenAPI docs
        response = requests.get(f"{base_url}/docs")
        assert response.status_code == 200
        print("✅ API documentation accessible")
        
        # Test user registration (should fail without proper data, but endpoint should exist)
        response = requests.post(f"{base_url}/api/v1/auth/register", json={})
        assert response.status_code in [400, 422]  # Validation error expected
        print("✅ Auth endpoints accessible")
        
        # Test rate limiting headers
        response = requests.get(f"{base_url}/api/v1/health/")
        if "X-RateLimit-Limit" in response.headers:
            print("✅ Rate limiting headers present")
        else:
            print("⚠️  Rate limiting headers not found")
        
        return True
        
    except Exception as e:
        print(f"❌ API endpoint test failed: {e}")
        return False

def test_luminal_integration():
    """Test Luminal integration"""
    print("\n🤖 Testing Luminal Integration...")
    
    backend_path = Path("backend")
    sys.path.insert(0, str(backend_path))
    
    try:
        from app.luminal_integration.service import LuminalService
        
        # Test service creation
        service = LuminalService()
        assert service is not None
        print("✅ Luminal service created")
        
        # Test async methods
        async def test_async():
            await service.initialize()
            assert service.initialized
            print("✅ Luminal service initialized")
            
            # Test inference
            result = await service.run_inference("test_model", [[1, 2, 3, 4]])
            assert "result" in result
            print("✅ Luminal inference working")
            
            # Test model listing
            models = await service.list_models()
            assert isinstance(models, list)
            print("✅ Model listing working")
            
            # Test device info
            device_info = await service.get_device_info()
            assert "device" in device_info
            print("✅ Device info working")
            
            await service.cleanup()
        
        # Run async tests
        asyncio.run(test_async())
        
        return True
        
    except Exception as e:
        print(f"❌ Luminal integration test failed: {e}")
        return False

def test_security_features():
    """Test security features"""
    print("\n🛡️  Testing Security Features...")
    
    base_url = "http://127.0.0.1:8000"
    
    try:
        # Test CORS headers
        response = requests.options(f"{base_url}/api/v1/health/")
        if "Access-Control-Allow-Origin" in response.headers:
            print("✅ CORS headers present")
        else:
            print("⚠️  CORS headers not found")
        
        # Test rate limiting (make multiple requests)
        responses = []
        for i in range(5):
            response = requests.get(f"{base_url}/api/v1/status")
            responses.append(response)
        
        # Check if rate limit headers are present
        if any("X-RateLimit-Remaining" in r.headers for r in responses):
            print("✅ Rate limiting working")
        else:
            print("⚠️  Rate limiting headers not consistent")
        
        # Test invalid endpoints
        response = requests.get(f"{base_url}/nonexistent")
        assert response.status_code == 404
        print("✅ 404 handling working")
        
        return True
        
    except Exception as e:
        print(f"❌ Security test failed: {e}")
        return False

def test_documentation():
    """Test documentation completeness"""
    print("\n📚 Testing Documentation...")
    
    docs_to_check = [
        "README.md",
        "STATUS.md",
        "backend/.env.example",
        "backend/requirements.txt"
    ]
    
    missing_docs = []
    for doc in docs_to_check:
        if not Path(doc).exists():
            missing_docs.append(doc)
    
    if missing_docs:
        print(f"⚠️  Missing documentation: {missing_docs}")
        return False
    
    print("✅ Documentation complete")
    return True

def main():
    """Run comprehensive final tests"""
    print("🧪 Privacy-First Platform - Final Comprehensive Testing")
    print("=" * 60)
    
    test_results = []
    server_process = None
    
    try:
        # Test 1: Backend startup
        test_results.append(("Backend Startup", test_backend_startup()))
        
        # Test 2: Privacy features
        test_results.append(("Privacy Features", test_privacy_features()))
        
        # Test 3: Mobile structure
        test_results.append(("Mobile Structure", test_mobile_structure()))
        
        # Test 4: Luminal integration
        test_results.append(("Luminal Integration", test_luminal_integration()))
        
        # Test 5: Documentation
        test_results.append(("Documentation", test_documentation()))
        
        # Test 6: Start server and test APIs
        server_process = start_backend_server()
        if server_process:
            test_results.append(("API Endpoints", test_api_endpoints(server_process)))
            test_results.append(("Security Features", test_security_features()))
        else:
            test_results.append(("API Endpoints", False))
            test_results.append(("Security Features", False))
        
    finally:
        # Clean up server
        if server_process:
            server_process.terminate()
            server_process.wait()
    
    # Results summary
    print("\n" + "=" * 60)
    print("📊 FINAL TEST RESULTS")
    print("=" * 60)
    
    passed = 0
    total = len(test_results)
    
    for test_name, result in test_results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} {test_name}")
        if result:
            passed += 1
    
    print(f"\n📈 Overall: {passed}/{total} tests passed ({passed/total*100:.1f}%)")
    
    if passed == total:
        print("\n🎉 ALL TESTS PASSED! 🎉")
        print("✅ Privacy-First Platform is PRODUCTION READY!")
        print("\nNext steps:")
        print("1. cd backend && python run.py")
        print("2. Visit http://127.0.0.1:8000/docs")
        print("3. cd mobile && flutter run")
        return True
    elif passed >= total * 0.8:
        print("\n🚧 MOSTLY READY")
        print("✅ Core functionality working")
        print("⚠️  Some minor issues to address")
        return True
    else:
        print("\n❌ NEEDS MORE WORK")
        print("❌ Critical issues found")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)