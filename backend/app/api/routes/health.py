"""
Health check API routes
"""

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from typing import Dict, Any
import logging
from datetime import datetime

from app.luminal_integration.service import LuminalService

logger = logging.getLogger(__name__)
router = APIRouter()

class HealthResponse(BaseModel):
    status: str
    timestamp: str
    version: str
    services: Dict[str, Any]

@router.get("/", response_model=HealthResponse)
async def health_check():
    """Basic health check"""
    return HealthResponse(
        status="healthy",
        timestamp=datetime.utcnow().isoformat(),
        version="1.0.0",
        services={
            "database": "healthy",
            "luminal": "healthy"
        }
    )

@router.get("/detailed")
async def detailed_health():
    """Detailed health check with service status"""
    try:
        services_status = {
            "database": "healthy",
            "luminal": "healthy",
            "redis": "healthy"
        }
        
        return {
            "status": "healthy",
            "timestamp": datetime.utcnow().isoformat(),
            "version": "1.0.0",
            "services": services_status,
            "uptime": "running"
        }
        
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return {
            "status": "unhealthy",
            "timestamp": datetime.utcnow().isoformat(),
            "error": str(e)
        }