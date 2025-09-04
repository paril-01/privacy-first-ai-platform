#!/usr/bin/env python3
"""
Simple import test to isolate the issue
"""

import sys
from pathlib import Path

# Add backend to path
backend_path = Path("backend")
sys.path.insert(0, str(backend_path))

print("Testing imports step by step...")

try:
    print("1. Testing config...")
    from app.core.config import settings
    print("✅ Config imported")
    
    print("2. Testing security...")
    from app.core.security import SecurityManager
    print("✅ Security imported")
    
    print("3. Testing database...")
    from app.core.database import User
    print("✅ Database imported")
    
    print("4. Testing auth router...")
    from app.api.routes.auth import router as auth_router
    print("✅ Auth router imported")
    
    print("5. Testing privacy router...")
    from app.api.routes.privacy import router as privacy_router
    print("✅ Privacy router imported")
    
    print("6. Testing AI processing router...")
    from app.api.routes.ai_processing import router as ai_router
    print("✅ AI router imported")
    
    print("7. Testing health router...")
    from app.api.routes.health import router as health_router
    print("✅ Health router imported")
    
    print("8. Testing Luminal service...")
    from app.luminal_integration.service import LuminalService
    print("✅ Luminal service imported")
    
    print("9. Testing main app...")
    from app.main import app
    print("✅ Main app imported")
    
    print("\n🎉 All imports successful!")
    
except Exception as e:
    print(f"❌ Import failed: {e}")
    import traceback
    traceback.print_exc()