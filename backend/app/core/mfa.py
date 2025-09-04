"""
Multi-Factor Authentication (MFA) implementation
TOTP-based 2FA with backup codes and QR code generation
"""

import pyotp
import qrcode
import secrets
import string
from io import BytesIO
from typing import List, Tuple, Optional
import base64
import logging
from datetime import datetime, timedelta

from app.core.config import settings
from app.core.security import SecurityManager

logger = logging.getLogger(__name__)

class MFAManager:
    """Multi-Factor Authentication Manager"""
    
    def __init__(self):
        self.security = SecurityManager()
    
    def generate_secret(self) -> str:
        """Generate a new TOTP secret"""
        return pyotp.random_base32()
    
    def generate_qr_code(self, user_email: str, secret: str) -> str:
        """Generate QR code for TOTP setup"""
        try:
            # Create TOTP URI
            totp_uri = pyotp.totp.TOTP(secret).provisioning_uri(
                name=user_email,
                issuer_name=settings.APP_NAME
            )
            
            # Generate QR code
            qr = qrcode.QRCode(version=1, box_size=10, border=5)
            qr.add_data(totp_uri)
            qr.make(fit=True)
            
            # Create QR code image
            img = qr.make_image(fill_color="black", back_color="white")
            
            # Convert to base64 string
            buffer = BytesIO()
            img.save(buffer, format='PNG')
            img_str = base64.b64encode(buffer.getvalue()).decode()
            
            logger.info(f"Generated QR code for user: {user_email}")
            return img_str
            
        except Exception as e:
            logger.error(f"Failed to generate QR code: {e}")
            raise
    
    def verify_totp(self, secret: str, token: str, window: int = 1) -> bool:
        """Verify TOTP token"""
        try:
            totp = pyotp.TOTP(secret)
            is_valid = totp.verify(token, valid_window=window)
            
            if is_valid:
                logger.info("TOTP token verified successfully")
            else:
                logger.warning("Invalid TOTP token provided")
            
            return is_valid
            
        except Exception as e:
            logger.error(f"TOTP verification failed: {e}")
            return False
    
    def generate_backup_codes(self, count: int = 10) -> List[str]:
        """Generate backup codes for account recovery"""
        codes = []
        for _ in range(count):
            # Generate 8-character alphanumeric code
            code = ''.join(secrets.choice(string.ascii_uppercase + string.digits) 
                          for _ in range(8))
            codes.append(code)
        
        logger.info(f"Generated {count} backup codes")
        return codes
    
    def hash_backup_codes(self, codes: List[str]) -> List[str]:
        """Hash backup codes for secure storage"""
        return [self.security.get_password_hash(code) for code in codes]
    
    def verify_backup_code(self, hashed_codes: List[str], provided_code: str) -> Tuple[bool, Optional[str]]:
        """Verify backup code and return the used code hash if valid"""
        for hashed_code in hashed_codes:
            if self.security.verify_password(provided_code, hashed_code):
                logger.info("Backup code verified successfully")
                return True, hashed_code
        
        logger.warning("Invalid backup code provided")
        return False, None
    
    def is_setup_required(self, user_mfa_secret: Optional[str]) -> bool:
        """Check if MFA setup is required"""
        return user_mfa_secret is None or user_mfa_secret == ""
    
    def validate_setup_token(self, secret: str, token: str) -> bool:
        """Validate token during MFA setup"""
        return self.verify_totp(secret, token, window=2)  # Larger window for setup

class BiometricAuthManager:
    """Biometric Authentication Manager for mobile preparation"""
    
    def __init__(self):
        self.security = SecurityManager()
    
    def generate_biometric_challenge(self, user_id: int) -> str:
        """Generate challenge for biometric authentication"""
        challenge = secrets.token_urlsafe(32)
        
        # In production, store this challenge temporarily with expiration
        logger.info(f"Generated biometric challenge for user {user_id}")
        return challenge
    
    def prepare_biometric_data(self, biometric_template: bytes) -> str:
        """Prepare biometric data for secure storage"""
        # Encrypt biometric template
        encrypted_template = self.security.encrypt_data(biometric_template.hex())
        
        logger.info("Biometric template prepared for storage")
        return encrypted_template
    
    def verify_biometric_response(self, stored_template: str, provided_template: bytes, challenge: str) -> bool:
        """Verify biometric authentication response"""
        try:
            # Decrypt stored template
            decrypted_template = self.security.decrypt_data(stored_template)
            stored_bytes = bytes.fromhex(decrypted_template)
            
            # In production, this would use proper biometric matching algorithms
            # For now, we'll do a simple comparison
            is_valid = stored_bytes == provided_template
            
            if is_valid:
                logger.info("Biometric authentication successful")
            else:
                logger.warning("Biometric authentication failed")
            
            return is_valid
            
        except Exception as e:
            logger.error(f"Biometric verification failed: {e}")
            return False

# Utility functions
def generate_mfa_recovery_codes() -> List[str]:
    """Generate recovery codes for MFA"""
    mfa_manager = MFAManager()
    return mfa_manager.generate_backup_codes()

def setup_user_mfa(user_email: str) -> Tuple[str, str, List[str]]:
    """Setup MFA for a user"""
    mfa_manager = MFAManager()
    
    # Generate secret and QR code
    secret = mfa_manager.generate_secret()
    qr_code = mfa_manager.generate_qr_code(user_email, secret)
    
    # Generate backup codes
    backup_codes = mfa_manager.generate_backup_codes()
    
    return secret, qr_code, backup_codes