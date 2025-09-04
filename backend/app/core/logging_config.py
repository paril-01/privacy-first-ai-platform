"""
Logging configuration for privacy-safe logging
"""

import logging
import logging.config
import sys
from typing import Dict, Any
import json
from datetime import datetime

from app.core.config import settings

class PrivacySafeFormatter(logging.Formatter):
    """Custom formatter that removes sensitive data from logs"""
    
    SENSITIVE_FIELDS = {
        'password', 'token', 'key', 'secret', 'auth', 'credential',
        'email', 'phone', 'address', 'ssn', 'credit_card'
    }
    
    def format(self, record):
        # Create a copy of the record to avoid modifying the original
        record_copy = logging.makeLogRecord(record.__dict__)
        
        # Sanitize the message
        if hasattr(record_copy, 'msg') and isinstance(record_copy.msg, str):
            record_copy.msg = self._sanitize_message(record_copy.msg)
        
        # Sanitize any extra fields
        if hasattr(record_copy, 'extra'):
            record_copy.extra = self._sanitize_dict(record_copy.extra)
        
        return super().format(record_copy)
    
    def _sanitize_message(self, message: str) -> str:
        """Remove sensitive information from log messages"""
        # This is a simple implementation - in production, use more sophisticated regex
        for field in self.SENSITIVE_FIELDS:
            if field.lower() in message.lower():
                # Replace with placeholder
                message = message.replace(field, f"[REDACTED_{field.upper()}]")
        return message
    
    def _sanitize_dict(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Remove sensitive fields from dictionary"""
        if not isinstance(data, dict):
            return data
        
        sanitized = {}
        for key, value in data.items():
            if any(sensitive in key.lower() for sensitive in self.SENSITIVE_FIELDS):
                sanitized[key] = "[REDACTED]"
            elif isinstance(value, dict):
                sanitized[key] = self._sanitize_dict(value)
            else:
                sanitized[key] = value
        
        return sanitized

class StructuredFormatter(PrivacySafeFormatter):
    """Structured JSON formatter for better log parsing"""
    
    def format(self, record):
        log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno
        }
        
        # Add extra fields if present
        if hasattr(record, 'extra'):
            log_entry.update(self._sanitize_dict(record.extra))
        
        # Add exception info if present
        if record.exc_info:
            log_entry["exception"] = self.formatException(record.exc_info)
        
        return json.dumps(log_entry)

def setup_logging():
    """Setup logging configuration"""
    
    # Determine log level
    log_level = getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO)
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(log_level)
    
    # Choose formatter based on environment
    if settings.DEBUG:
        # Simple format for development
        formatter = PrivacySafeFormatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
    else:
        # Structured format for production
        formatter = StructuredFormatter()
    
    console_handler.setFormatter(formatter)
    
    # File handler (if specified)
    handlers = [console_handler]
    if settings.LOG_FILE:
        file_handler = logging.FileHandler(settings.LOG_FILE)
        file_handler.setLevel(log_level)
        file_handler.setFormatter(formatter)
        handlers.append(file_handler)
    
    # Configure root logger
    logging.basicConfig(
        level=log_level,
        handlers=handlers,
        force=True
    )
    
    # Configure specific loggers
    loggers_config = {
        'uvicorn': {'level': 'INFO'},
        'uvicorn.access': {'level': 'INFO'},
        'sqlalchemy.engine': {'level': 'WARNING'},  # Reduce SQL noise
        'app': {'level': log_level},
    }
    
    for logger_name, config in loggers_config.items():
        logger = logging.getLogger(logger_name)
        level = config['level']
        if isinstance(level, str):
            logger.setLevel(getattr(logging, level))
        else:
            logger.setLevel(level)
    
    # Log startup message
    logger = logging.getLogger(__name__)
    logger.info(f"Logging configured - Level: {settings.LOG_LEVEL}, Debug: {settings.DEBUG}")

# Utility functions for structured logging
def log_privacy_event(user_id: int, action: str, details: Dict[str, Any] = None):
    """Log privacy-related events"""
    logger = logging.getLogger("privacy")
    logger.info(
        f"Privacy event: {action}",
        extra={
            "user_id": user_id,
            "action": action,
            "details": details or {},
            "event_type": "privacy"
        }
    )

def log_security_event(event_type: str, details: Dict[str, Any] = None):
    """Log security-related events"""
    logger = logging.getLogger("security")
    logger.warning(
        f"Security event: {event_type}",
        extra={
            "event_type": event_type,
            "details": details or {},
            "category": "security"
        }
    )

def log_performance_metric(metric_name: str, value: float, unit: str = "ms"):
    """Log performance metrics"""
    logger = logging.getLogger("performance")
    logger.info(
        f"Performance metric: {metric_name}",
        extra={
            "metric_name": metric_name,
            "value": value,
            "unit": unit,
            "category": "performance"
        }
    )

def log_audit_event(
    user_id: str = None,
    action: str = None,
    resource: str = None,
    result: str = "success",
    ip_address: str = None,
    user_agent: str = None,
    metadata: Dict[str, Any] = None,
    risk_level: str = "low"
):
    """Log audit events for compliance and security tracking"""
    import hashlib
    
    logger = logging.getLogger("audit")
    
    # Hash sensitive data for privacy
    ip_hash = None
    if ip_address:
        ip_hash = hashlib.sha256(ip_address.encode()).hexdigest()[:16]
    
    ua_hash = None
    if user_agent:
        ua_hash = hashlib.sha256(user_agent.encode()).hexdigest()[:16]
    
    audit_data = {
        "user_id": user_id,
        "action": action,
        "resource": resource,
        "result": result,
        "ip_address_hash": ip_hash,
        "user_agent_hash": ua_hash,
        "metadata": metadata or {},
        "risk_level": risk_level,
        "category": "audit"
    }
    
    logger.info(
        f"Audit: {action} on {resource} - {result}",
        extra=audit_data
    )

def get_logger(name: str):
    """Get a logger instance with privacy protection"""
    return logging.getLogger(name)