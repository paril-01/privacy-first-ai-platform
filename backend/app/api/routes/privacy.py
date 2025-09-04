"""
Privacy management API routes
"""

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Dict, Any, List
import logging
from datetime import datetime, timedelta

from app.core.database import get_db, User, PrivacyAuditLog, AITask
from app.core.security import verify_token

logger = logging.getLogger(__name__)
router = APIRouter()
security = HTTPBearer()

# Pydantic models
class PrivacySettings(BaseModel):
    local_processing_preferred: bool = True
    data_sharing_consent: Dict[str, bool] = {}
    retention_periods: Dict[str, int] = {}  # in hours
    encryption_level: str = "AES256"

class ConsentUpdate(BaseModel):
    consent_type: str
    granted: bool
    details: Dict[str, Any] = {}

class DataDeletionRequest(BaseModel):
    data_types: List[str] = ["all"]
    confirm: bool = False

class AuditLogEntry(BaseModel):
    id: int
    action: str
    details: Dict[str, Any]
    timestamp: str

async def get_current_user_id(token: str = Depends(security)) -> int:
    """Get current user ID from token"""
    payload = verify_token(token.credentials)
    return int(payload.get("sub"))

@router.get("/settings", response_model=PrivacySettings)
async def get_privacy_settings(
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):
    """Get user's privacy settings"""
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        settings = user.privacy_settings or {}
        
        return PrivacySettings(
            local_processing_preferred=settings.get("local_processing_preferred", True),
            data_sharing_consent=settings.get("data_sharing_consent", {}),
            retention_periods=settings.get("retention_periods", {"default": 24}),
            encryption_level=settings.get("encryption_level", "AES256")
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get privacy settings: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get privacy settings"
        )

@router.put("/settings")
async def update_privacy_settings(
    settings: PrivacySettings,
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):
    """Update user's privacy settings"""
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Update privacy settings
        user.privacy_settings = {
            "local_processing_preferred": settings.local_processing_preferred,
            "data_sharing_consent": settings.data_sharing_consent,
            "retention_periods": settings.retention_periods,
            "encryption_level": settings.encryption_level,
            "updated_at": datetime.utcnow().isoformat()
        }
        
        db.commit()
        
        # Log the change
        audit_log = PrivacyAuditLog(
            user_id=user_id,
            action="privacy_settings_updated",
            details={"settings": settings.dict()}
        )
        db.add(audit_log)
        db.commit()
        
        logger.info(f"Privacy settings updated for user {user_id}")
        
        return {"message": "Privacy settings updated successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update privacy settings: {e}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update privacy settings"
        )

@router.post("/consent")
async def update_consent(
    consent: ConsentUpdate,
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):
    """Update user consent for specific data usage"""
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Update consent in privacy settings
        privacy_settings = user.privacy_settings or {}
        data_sharing_consent = privacy_settings.get("data_sharing_consent", {})
        data_sharing_consent[consent.consent_type] = consent.granted
        
        privacy_settings["data_sharing_consent"] = data_sharing_consent
        user.privacy_settings = privacy_settings
        
        db.commit()
        
        # Log consent change
        audit_log = PrivacyAuditLog(
            user_id=user_id,
            action="consent_updated",
            details={
                "consent_type": consent.consent_type,
                "granted": consent.granted,
                "details": consent.details
            }
        )
        db.add(audit_log)
        db.commit()
        
        logger.info(f"Consent updated for user {user_id}: {consent.consent_type} = {consent.granted}")
        
        return {"message": "Consent updated successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update consent: {e}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update consent"
        )

@router.delete("/data")
async def delete_user_data(
    deletion_request: DataDeletionRequest,
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):
    """Delete user data based on request"""
    try:
        if not deletion_request.confirm:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Data deletion must be confirmed"
            )
        
        deleted_items = []
        
        # Delete AI tasks if requested
        if "all" in deletion_request.data_types or "ai_tasks" in deletion_request.data_types:
            ai_tasks = db.query(AITask).filter(AITask.user_id == user_id).all()
            for task in ai_tasks:
                db.delete(task)
                deleted_items.append(f"ai_task_{task.id}")
        
        # Delete audit logs if requested (keep recent ones for compliance)
        if "all" in deletion_request.data_types or "audit_logs" in deletion_request.data_types:
            old_logs = db.query(PrivacyAuditLog).filter(
                PrivacyAuditLog.user_id == user_id,
                PrivacyAuditLog.timestamp < datetime.utcnow() - timedelta(days=30)
            ).all()
            for log in old_logs:
                db.delete(log)
                deleted_items.append(f"audit_log_{log.id}")
        
        db.commit()
        
        # Log the deletion
        audit_log = PrivacyAuditLog(
            user_id=user_id,
            action="data_deleted",
            details={
                "data_types": deletion_request.data_types,
                "items_deleted": len(deleted_items)
            }
        )
        db.add(audit_log)
        db.commit()
        
        logger.info(f"Data deleted for user {user_id}: {len(deleted_items)} items")
        
        return {
            "message": "Data deleted successfully",
            "items_deleted": len(deleted_items),
            "data_types": deletion_request.data_types
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete user data: {e}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete user data"
        )

@router.get("/audit-log", response_model=List[AuditLogEntry])
async def get_audit_log(
    limit: int = 50,
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):
    """Get user's privacy audit log"""
    try:
        logs = db.query(PrivacyAuditLog).filter(
            PrivacyAuditLog.user_id == user_id
        ).order_by(
            PrivacyAuditLog.timestamp.desc()
        ).limit(limit).all()
        
        return [
            AuditLogEntry(
                id=log.id,
                action=log.action,
                details=log.details or {},
                timestamp=log.timestamp.isoformat()
            )
            for log in logs
        ]
        
    except Exception as e:
        logger.error(f"Failed to get audit log: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get audit log"
        )

@router.get("/export")
async def export_user_data(
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):
    """Export all user data (GDPR compliance)"""
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Collect all user data
        export_data = {
            "user_info": {
                "id": user.id,
                "email": user.email,
                "created_at": user.created_at.isoformat(),
                "last_login": user.last_login.isoformat() if user.last_login else None,
                "privacy_settings": user.privacy_settings
            },
            "ai_tasks": [],
            "audit_logs": []
        }
        
        # Get AI tasks
        ai_tasks = db.query(AITask).filter(AITask.user_id == user_id).all()
        for task in ai_tasks:
            export_data["ai_tasks"].append({
                "id": task.id,
                "task_type": task.task_type,
                "status": task.status,
                "created_at": task.created_at.isoformat(),
                "processing_location": task.processing_location
            })
        
        # Get audit logs
        audit_logs = db.query(PrivacyAuditLog).filter(
            PrivacyAuditLog.user_id == user_id
        ).all()
        for log in audit_logs:
            export_data["audit_logs"].append({
                "id": log.id,
                "action": log.action,
                "details": log.details,
                "timestamp": log.timestamp.isoformat()
            })
        
        # Log the export
        audit_log = PrivacyAuditLog(
            user_id=user_id,
            action="data_exported",
            details={"export_timestamp": datetime.utcnow().isoformat()}
        )
        db.add(audit_log)
        db.commit()
        
        return export_data
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to export user data: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to export user data"
        )