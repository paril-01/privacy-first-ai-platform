#!/usr/bin/env python3
"""
Quick deployment test script
Tests the platform locally before Railway deployment
"""

import requests
import time
import subprocess
import sys
import os
from pathlib import Path

def test_local_deployment():
    """Test the platform locally"""
    print("🧪 Testing Privacy-First AI Platform Deployment")
    print("=" * 50)
    
    # Check if we're in the right directory
    if not Path("backend/app/main.py").exists():
        print("❌ Error: Please run from privacy-platform directory")
        return False
    
    print("📁 Directory structure: ✅")
    
    # Test backend startup
    print("\n🚀 Testing backend startup...")
    try:
        # Start backend in background
        backend_process = subprocess.Popen([
            sys.executable, "-m", "uvicorn", "backend.app.main:app", 
            "--host", "127.0.0.1", "--port", "8000"
        ], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        
        # Wait for startup
        time.sleep(5)
        
        # Test health endpoint
        response = requests.get("http://127.0.0.1:8000/api/v1/health", timeout=10)
        if response.status_code == 200:
            print("✅ Backend health check: PASSED")
        else:
            print(f"❌ Backend health check: FAILED ({response.status_code})")
            return False
            
        # Test frontend serving
        response = requests.get("http://127.0.0.1:8000/", timeout=10)
        if response.status_code == 200 and "Privacy-First AI" in response.text:
            print("✅ Frontend serving: PASSED")
        else:
            print("❌ Frontend serving: FAILED")
            return False
            
        # Test API docs
        try:
            response = requests.get("http://127.0.0.1:8000/docs", timeout=10)
            if response.status_code == 200:
                print("✅ API documentation: PASSED")
            else:
                print(f"⚠️  API documentation: Different endpoint ({response.status_code})")
        except Exception as e:
            print(f"⚠️  API documentation: May not be available ({e})")
            
        # Stop backend
        backend_process.terminate()
        backend_process.wait()
        
        print("\n🎉 Core tests PASSED! Ready for Railway deployment.")
        return True
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        if 'backend_process' in locals():
            backend_process.terminate()
        return False

def check_deployment_files():
    """Check if all deployment files are present"""
    print("\n📋 Checking deployment files...")
    
    required_files = [
        "Dockerfile",
        "railway.json",
        "backend/requirements.txt",
        "frontend/index.html",
        "README.md"
    ]
    
    all_present = True
    for file in required_files:
        if Path(file).exists():
            print(f"✅ {file}")
        else:
            print(f"❌ {file} - MISSING")
            all_present = False
    
    return all_present

def main():
    """Main test function"""
    print("🔒 Privacy-First AI Platform - Deployment Test")
    print("=" * 55)
    
    # Check deployment files
    if not check_deployment_files():
        print("\n❌ Missing deployment files. Please check your setup.")
        return
    
    # Test local deployment
    if test_local_deployment():
        print("\n🚀 READY FOR RAILWAY DEPLOYMENT!")
        print("\nNext steps:")
        print("1. Push to GitHub: git push origin main")
        print("2. Deploy to Railway: railway up")
        print("3. Set environment variables in Railway dashboard")
        print("4. Test your deployed app!")
    else:
        print("\n❌ Local tests failed. Please fix issues before deploying.")

if __name__ == "__main__":
    main()