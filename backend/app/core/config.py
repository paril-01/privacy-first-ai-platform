"""
Configuration settings for the Privacy-First Platform
"""

import os
from pathlib import Path
from typing import List, Optional

class Settings:
    """Application settings"""
    
    def __init__(self):
        # Basic app settings
        self.APP_NAME = "Privacy-First Platform"
        self.VERSION = "1.0.0"
        self.DEBUG = os.getenv("DEBUG", "false").lower() == "true"
        
        # Server settings
        self.HOST = os.getenv("HOST", "127.0.0.1")
        self.PORT = int(os.getenv("PORT", "8000"))
        
        # Security settings
        self.SECRET_KEY = os.getenv("SECRET_KEY", "your-secret-key-change-in-production")
        self.ALGORITHM = "HS256"
        self.ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
        self.REFRESH_TOKEN_EXPIRE_DAYS = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "7"))
        
        # Database settings
        self.DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./privacy_platform.db")
        
        # Redis settings
        self.REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379")
        
        # CORS settings
        default_origins = "http://localhost:3000,http://127.0.0.1:3000,https://*.railway.app,https://*.up.railway.app"
        origins = os.getenv("ALLOWED_ORIGINS", default_origins)
        self.ALLOWED_ORIGINS = [origin.strip() for origin in origins.split(",")]
        
        # Privacy settings
        self.DATA_RETENTION_HOURS = int(os.getenv("DATA_RETENTION_HOURS", "24"))
        self.AUTO_CLEANUP_ENABLED = os.getenv("AUTO_CLEANUP_ENABLED", "true").lower() == "true"
        self.ENCRYPTION_KEY = os.getenv("ENCRYPTION_KEY")
        
        # Rate limiting
        self.RATE_LIMIT_REQUESTS = int(os.getenv("RATE_LIMIT_REQUESTS", "100"))
        self.RATE_LIMIT_WINDOW = int(os.getenv("RATE_LIMIT_WINDOW", "60"))
        
        # Logging
        self.LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
        self.LOG_FILE = os.getenv("LOG_FILE")
        
        # Luminal settings
        self.LUMINAL_MODEL_PATH = os.getenv("LUMINAL_MODEL_PATH", "./models")
        self.LUMINAL_DEVICE = os.getenv("LUMINAL_DEVICE", "cpu")
        self.LUMINAL_CACHE_SIZE = int(os.getenv("LUMINAL_CACHE_SIZE", "1024"))
        
        # File upload settings
        self.MAX_UPLOAD_SIZE = int(os.getenv("MAX_UPLOAD_SIZE", str(10 * 1024 * 1024)))
        self.UPLOAD_DIR = os.getenv("UPLOAD_DIR", "./uploads")
        
        # Ensure required directories exist
        Path(self.LUMINAL_MODEL_PATH).mkdir(parents=True, exist_ok=True)
        Path(self.UPLOAD_DIR).mkdir(parents=True, exist_ok=True)

# Create settings instance
settings = Settings()