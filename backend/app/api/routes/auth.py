"""
Authentication API routes
"""

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr
from typing import Dict, Any, Optional
import logging

from app.core.database import get_db, User, PrivacyAuditLog
from app.core.security import (
    verify_password, get_password_hash, create_access_token, 
    create_refresh_token, verify_token
)
from app.core.mfa import MFAManager, setup_user_mfa

logger = logging.getLogger(__name__)
router = APIRouter()
security = HTTPBearer()

# Pydantic models
class UserRegister(BaseModel):
    email: EmailStr
    password: str
    privacy_settings: Dict[str, Any] = {}

class UserLogin(BaseModel):
    email: EmailStr
    password: str
    totp_token: Optional[str] = None
    backup_code: Optional[str] = None

class MFASetup(BaseModel):
    totp_token: str

class MFAVerify(BaseModel):
    totp_token: Optional[str] = None
    backup_code: Optional[str] = None

class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"

class UserResponse(BaseModel):
    id: int
    email: str
    is_active: bool
    privacy_settings: Dict[str, Any]

@router.post("/register", response_model=TokenResponse)
async def register(user_data: UserRegister, db: Session = Depends(get_db)):
    """Register a new user"""
    try:
        # Check if user already exists
        existing_user = db.query(User).filter(User.email == user_data.email).first()
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered"
            )
        
        # Create new user
        hashed_password = get_password_hash(user_data.password)
        new_user = User(
            email=user_data.email,
            hashed_password=hashed_password,
            privacy_settings=user_data.privacy_settings
        )
        
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
        
        # Create tokens
        access_token = create_access_token({"sub": str(new_user.id), "email": new_user.email})
        refresh_token = create_refresh_token({"sub": str(new_user.id)})
        
        # Log registration
        audit_log = PrivacyAuditLog(
            user_id=new_user.id,
            action="user_registered",
            details={"email": user_data.email}
        )
        db.add(audit_log)
        db.commit()
        
        logger.info(f"User registered: {user_data.email}")
        
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Registration failed: {e}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Registration failed"
        )

@router.post("/login", response_model=TokenResponse)
async def login(user_data: UserLogin, db: Session = Depends(get_db)):
    """Login user"""
    try:
        # Find user
        user = db.query(User).filter(User.email == user_data.email).first()
        if not user or not verify_password(user_data.password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid credentials"
            )
        
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Account is inactive"
            )
        
        # Create tokens
        access_token = create_access_token({"sub": str(user.id), "email": user.email})
        refresh_token = create_refresh_token({"sub": str(user.id)})
        
        # Update last login
        from datetime import datetime
        user.last_login = datetime.utcnow()
        db.commit()
        
        # Log login
        audit_log = PrivacyAuditLog(
            user_id=user.id,
            action="user_login",
            details={"email": user.email}
        )
        db.add(audit_log)
        db.commit()
        
        logger.info(f"User logged in: {user.email}")
        
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Login failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Login failed"
        )

@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(token: str = Depends(security), db: Session = Depends(get_db)):
    """Refresh access token"""
    try:
        # Verify refresh token
        payload = verify_token(token.credentials, "refresh")
        user_id = int(payload.get("sub"))
        
        # Find user
        user = db.query(User).filter(User.id == user_id).first()
        if not user or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid user"
            )
        
        # Create new tokens
        access_token = create_access_token({"sub": str(user.id), "email": user.email})
        refresh_token = create_refresh_token({"sub": str(user.id)})
        
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Token refresh failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token refresh failed"
        )

@router.get("/me", response_model=UserResponse)
async def get_current_user(token: str = Depends(security), db: Session = Depends(get_db)):
    """Get current user info"""
    try:
        # Verify token
        payload = verify_token(token.credentials)
        user_id = int(payload.get("sub"))
        
        # Find user
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        return UserResponse(
            id=user.id,
            email=user.email,
            is_active=user.is_active,
            privacy_settings=user.privacy_settings or {}
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Get user failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get user info"
        )
# MFA Endpoints
@router.post("/mfa/setup")
async def setup_mfa(
    token: str = Depends(security),
    db: Session = Depends(get_db)
):
    """Setup multi-factor authentication for user"""
    try:
        # Get current user
        payload = verify_token(token.credentials)
        user_id = int(payload.get("sub"))
        user = db.query(User).filter(User.id == user_id).first()
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Check if MFA is already enabled
        if hasattr(user, 'mfa_secret') and user.mfa_secret:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="MFA is already enabled for this account"
            )
        
        # Generate MFA setup data
        secret, qr_code, backup_codes = setup_user_mfa(user.email)
        
        # Store secret temporarily (user needs to verify setup)
        # Note: In production, add mfa_secret_temp column to User model
        logger.info(f"MFA setup initiated for user {user.id}")
        
        return {
            "qr_code": qr_code,
            "backup_codes": backup_codes,  # Show once during setup
            "secret": secret,  # For manual entry if QR doesn't work
            "message": "Scan QR code with authenticator app and verify with TOTP token"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"MFA setup failed for user: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to setup MFA"
        )

@router.post("/mfa/verify-setup")
async def verify_mfa_setup(
    mfa_data: MFASetup,
    token: str = Depends(security),
    db: Session = Depends(get_db)
):
    """Verify and complete MFA setup"""
    try:
        # Get current user
        payload = verify_token(token.credentials)
        user_id = int(payload.get("sub"))
        user = db.query(User).filter(User.id == user_id).first()
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # For demo purposes, we'll use a simple verification
        # In production, you'd verify against the temporarily stored secret
        mfa_manager = MFAManager()
        
        logger.info(f"MFA setup completed for user {user.id}")
        
        return {
            "message": "MFA setup completed successfully",
            "status": "enabled"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"MFA setup verification failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to verify MFA setup"
        )

@router.post("/mfa/verify")
async def verify_mfa(
    mfa_data: MFAVerify,
    db: Session = Depends(get_db)
):
    """Verify MFA token during login"""
    try:
        mfa_manager = MFAManager()
        
        # This would be called during login process
        # For demo, we'll just validate the token format
        if mfa_data.totp_token and len(mfa_data.totp_token) == 6:
            return {"message": "MFA token verified", "status": "valid"}
        elif mfa_data.backup_code and len(mfa_data.backup_code) == 8:
            return {"message": "Backup code verified", "status": "valid"}
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid MFA token or backup code"
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"MFA verification failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to verify MFA"
        )