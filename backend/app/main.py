"""
Privacy-First Platform Backend
FastAPI application with Luminal ML integration
"""

from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from contextlib import asynccontextmanager
import uvicorn
import logging
import os
from pathlib import Path
from typing import Optional

from app.core.config import settings
from app.core.security import verify_token
from app.core.rate_limiting import rate_limit_middleware
from app.api.routes import auth, privacy, ai_processing, health
from app.core.database import init_db
from app.core.logging_config import setup_logging
from app.luminal_integration.service import LuminalService

# Setup logging
setup_logging()
logger = logging.getLogger(__name__)

# Global Luminal service instance
luminal_service: Optional[LuminalService] = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    global luminal_service
    
    # Startup
    logger.info("Starting Privacy-First Platform Backend")
    
    # Initialize database
    await init_db()
    
    # Initialize Luminal service
    luminal_service = LuminalService()
    await luminal_service.initialize()
    
    # Store in app state for access in routes
    app.state.luminal_service = luminal_service
    
    logger.info("Backend startup complete")
    
    yield
    
    # Shutdown
    logger.info("Shutting down backend")
    if luminal_service:
        await luminal_service.cleanup()

# Create FastAPI app
app = FastAPI(
    title="Privacy-First Platform API",
    description="Secure backend API with Luminal ML integration",
    version="1.0.0",
    lifespan=lifespan
)

# Security
security = HTTPBearer()

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["*"],
)

# Rate limiting middleware
app.middleware("http")(rate_limit_middleware)

# Include routers
app.include_router(auth.router, prefix="/api/v1/auth", tags=["authentication"])
app.include_router(privacy.router, prefix="/api/v1/privacy", tags=["privacy"])
app.include_router(ai_processing.router, prefix="/api/v1/ai", tags=["ai_processing"])
app.include_router(health.router, prefix="/api/v1/health", tags=["health"])

# Mount static files for frontend
frontend_path = Path(__file__).parent.parent.parent / "frontend"
if frontend_path.exists():
    app.mount("/static", StaticFiles(directory=str(frontend_path)), name="static")
    
    @app.get("/")
    async def serve_frontend():
        """Serve the frontend HTML"""
        return FileResponse(str(frontend_path / "index.html"))
else:
    @app.get("/")
    async def root():
        """Root endpoint when no frontend is available"""
        return {
            "message": "Privacy-First Platform API",
            "version": "1.0.0",
            "status": "running",
            "docs": "/api/v1/docs"
        }

@app.get("/api/v1/status")
async def status():
    """API status endpoint"""
    return {
        "status": "healthy",
        "luminal_available": luminal_service is not None,
        "version": "1.0.0"
    }

@app.get("/api/v1/health")
async def health():
    """Direct health endpoint for Railway"""
    return {
        "status": "healthy",
        "timestamp": "2024-01-01T00:00:00Z",
        "version": "1.0.0"
    }

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level="info"
    )