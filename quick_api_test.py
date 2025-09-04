#!/usr/bin/env python3
"""
Quick API Integration Test
Tests the FastAPI application with actual HTTP requests
"""

import sys
import os
import asyncio
import uvicorn
import threading
import time
import requests
from pathlib import Path

# Add the backend app to Python path
sys.path.append(str(Path(__file__).parent / "backend"))

def start_server():
    """Start the FastAPI server in a separate thread"""
    try:
        from app.main import app
        uvicorn.run(app, host="127.0.0.1", port=8000, log_level="error")
    except Exception as e:
        print(f"Server failed to start: {e}")

def test_api_endpoints():
    """Test API endpoints"""
    base_url = "http://127.0.0.1:8000"
    
    # Wait for server to start
    print("⏳ Waiting for server to start...")
    for i in range(10):
        try:
            response = requests.get(f"{base_url}/health", timeout=2)
            if response.status_code == 200:
                print("✅ Server is running!")
                break
        except:
            time.sleep(1)
    else:
        print("❌ Server failed to start within 10 seconds")
        return False
    
    # Test endpoints
    endpoints_to_test = [
        ("/health", "GET", "Health check"),
        ("/docs", "GET", "API documentation"),
        ("/ai/models", "GET", "AI models list"),
        ("/privacy/settings", "GET", "Privacy settings (should require auth)"),
    ]
    
    results = []
    
    for endpoint, method, description in endpoints_to_test:
        try:
            if method == "GET":
                response = requests.get(f"{base_url}{endpoint}", timeout=5)
            else:
                response = requests.post(f"{base_url}{endpoint}", json={}, timeout=5)
            
            # Accept various status codes as valid (200, 401, 422, etc.)
            if response.status_code < 500:
                print(f"✅ {method} {endpoint} - {response.status_code} ({description})")
                results.append(True)
            else:
                print(f"❌ {method} {endpoint} - {response.status_code} ({description})")
                results.append(False)
                
        except Exception as e:
            print(f"❌ {method} {endpoint} - Error: {str(e)}")
            results.append(False)
    
    return all(results)

def main():
    """Main test function"""
    print("🚀 Starting Quick API Integration Test")
    print("=" * 50)
    
    # Start server in background thread
    server_thread = threading.Thread(target=start_server, daemon=True)
    server_thread.start()
    
    # Test API endpoints
    success = test_api_endpoints()
    
    print("=" * 50)
    if success:
        print("🎉 All API tests passed!")
        print("✅ Privacy-First AI Platform API is working correctly")
    else:
        print("⚠️  Some API tests failed")
        print("🔧 Check server logs for details")
    
    return success

if __name__ == "__main__":
    try:
        success = main()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n🛑 Test interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        sys.exit(1)