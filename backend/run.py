#!/usr/bin/env python3
"""
Privacy-First Platform Backend Runner
Simple script to start the backend server
"""

import uvicorn
import os
import sys
from pathlib import Path

# Add the app directory to Python path
sys.path.insert(0, str(Path(__file__).parent))

def main():
    """Main entry point"""
    # Check if .env file exists, if not copy from example
    env_file = Path(".env")
    env_example = Path(".env.example")
    
    if not env_file.exists() and env_example.exists():
        print("Creating .env file from .env.example")
        env_file.write_text(env_example.read_text())
        print("Please edit .env file with your configuration")
    
    # Start the server
    print("Starting Privacy-First Platform Backend...")
    print("API Documentation will be available at: http://127.0.0.1:8000/docs")
    
    uvicorn.run(
        "app.main:app",
        host="127.0.0.1",
        port=8000,
        reload=True,
        log_level="info"
    )

if __name__ == "__main__":
    main()