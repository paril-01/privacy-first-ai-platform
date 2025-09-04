#!/usr/bin/env python3
"""
Privacy-First Platform Setup Script
"""

import subprocess
import sys
import os
from pathlib import Path

def run_command(command, cwd=None):
    """Run a command and return success status"""
    try:
        result = subprocess.run(command, shell=True, cwd=cwd, check=True, 
                              capture_output=True, text=True)
        print(f"✓ {command}")
        return True
    except subprocess.CalledProcessError as e:
        print(f"✗ {command}")
        print(f"Error: {e.stderr}")
        return False

def main():
    """Main setup function"""
    print("🚀 Setting up Privacy-First Platform...")
    
    # Check Python version
    if sys.version_info < (3, 8):
        print("❌ Python 3.8 or higher is required")
        sys.exit(1)
    
    print(f"✓ Python {sys.version_info.major}.{sys.version_info.minor} detected")
    
    # Setup backend
    print("\n📦 Setting up backend...")
    backend_dir = Path("backend")
    
    if not backend_dir.exists():
        print("❌ Backend directory not found")
        sys.exit(1)
    
    # Install Python dependencies
    print("Installing Python dependencies...")
    if not run_command("pip install -r requirements.txt", cwd=backend_dir):
        print("❌ Failed to install Python dependencies")
        sys.exit(1)
    
    # Create .env file if it doesn't exist
    env_file = backend_dir / ".env"
    env_example = backend_dir / ".env.example"
    
    if not env_file.exists() and env_example.exists():
        print("Creating .env file...")
        env_file.write_text(env_example.read_text())
        print("✓ .env file created")
    
    # Setup mobile app
    print("\n📱 Checking mobile app...")
    mobile_dir = Path("mobile")
    
    if mobile_dir.exists():
        print("✓ Mobile app directory found")
        
        # Check if Flutter is available
        try:
            result = subprocess.run(["flutter", "--version"], capture_output=True, text=True)
            if result.returncode == 0:
                print("✓ Flutter is available")
                
                # Install Flutter dependencies
                print("Installing Flutter dependencies...")
                if run_command("flutter pub get", cwd=mobile_dir):
                    print("✓ Flutter dependencies installed")
                else:
                    print("⚠️  Flutter dependencies installation failed")
            else:
                print("⚠️  Flutter not found - mobile app setup skipped")
        except FileNotFoundError:
            print("⚠️  Flutter not found - mobile app setup skipped")
    else:
        print("⚠️  Mobile app directory not found")
    
    # Create necessary directories
    print("\n📁 Creating directories...")
    directories = [
        backend_dir / "models",
        backend_dir / "uploads",
        backend_dir / "logs"
    ]
    
    for directory in directories:
        directory.mkdir(parents=True, exist_ok=True)
        print(f"✓ Created {directory}")
    
    print("\n🎉 Setup complete!")
    print("\nNext steps:")
    print("1. Edit backend/.env with your configuration")
    print("2. Start the backend: cd backend && python run.py")
    print("3. Visit http://127.0.0.1:8000/docs for API documentation")
    
    if mobile_dir.exists():
        print("4. Start the mobile app: cd mobile && flutter run")

if __name__ == "__main__":
    main()