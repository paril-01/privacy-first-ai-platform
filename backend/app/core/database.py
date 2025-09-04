"""
Database configuration and models
"""

from sqlalchemy import create_engine, Column, Integer, String, DateTime, Boolean, Text, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.sql import func
from datetime import datetime, timedelta
import logging

from app.core.config import settings

logger = logging.getLogger(__name__)

# Database setup
engine = create_engine(
    settings.DATABASE_URL,
    connect_args={"check_same_thread": False} if "sqlite" in settings.DATABASE_URL else {}
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Database Models
class User(Base):
    """User model"""
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=func.now())
    last_login = Column(DateTime, nullable=True)
    
    # Privacy settings
    data_retention_hours = Column(Integer, default=24)
    local_processing_preferred = Column(Boolean, default=True)
    privacy_settings = Column(JSON, default={})
    
    # MFA fields
    mfa_enabled = Column(Boolean, default=False)
    mfa_secret = Column(String(255), nullable=True)
    mfa_secret_temp = Column(String(255), nullable=True)  # Temporary during setup
    mfa_backup_codes = Column(JSON, nullable=True)  # Hashed backup codes

class AITask(Base):
    """AI processing task model"""
    __tablename__ = "ai_tasks"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False)
    task_type = Column(String, nullable=False)
    input_data_hash = Column(String, nullable=False)  # Never store actual data
    processing_location = Column(String, default="local")  # "local" or "backend"
    status = Column(String, default="pending")  # pending, processing, completed, failed
    created_at = Column(DateTime, default=func.now())
    completed_at = Column(DateTime, nullable=True)
    auto_delete_at = Column(DateTime, nullable=False)
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Set auto-delete time based on user's retention settings
        retention_hours = kwargs.get('retention_hours', 24)
        self.auto_delete_at = datetime.utcnow() + timedelta(hours=retention_hours)

class PrivacyAuditLog(Base):
    """Privacy audit log model"""
    __tablename__ = "privacy_audit_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False)
    action = Column(String, nullable=False)  # data_access, data_delete, consent_change, etc.
    details = Column(JSON, default={})
    ip_address = Column(String, nullable=True)
    user_agent = Column(String, nullable=True)
    timestamp = Column(DateTime, default=func.now())

class ModelMetadata(Base):
    """ML model metadata"""
    __tablename__ = "model_metadata"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    version = Column(String, nullable=False)
    model_type = Column(String, nullable=False)  # luminal, onnx, tflite
    device_compatibility = Column(JSON, default=[])  # ["cpu", "cuda", "metal"]
    privacy_level = Column(String, default="high")  # high, medium, low
    model_size_mb = Column(Integer, nullable=False)
    luminal_graph_hash = Column(String, nullable=True)
    created_at = Column(DateTime, default=func.now())
    is_active = Column(Boolean, default=True)

class DataCleanupJob(Base):
    """Data cleanup job tracking"""
    __tablename__ = "data_cleanup_jobs"
    
    id = Column(Integer, primary_key=True, index=True)
    job_type = Column(String, nullable=False)  # expired_tasks, user_data, temp_files
    scheduled_for = Column(DateTime, nullable=False)
    status = Column(String, default="pending")  # pending, running, completed, failed
    items_processed = Column(Integer, default=0)
    created_at = Column(DateTime, default=func.now())
    completed_at = Column(DateTime, nullable=True)

# Database dependency
def get_db() -> Session:
    """Get database session"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Database initialization
async def init_db():
    """Initialize database tables"""
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.error(f"Database initialization failed: {e}")
        raise

# Cleanup utilities
async def cleanup_expired_data():
    """Clean up expired data based on retention policies"""
    db = SessionLocal()
    try:
        # Clean up expired AI tasks
        expired_tasks = db.query(AITask).filter(
            AITask.auto_delete_at <= datetime.utcnow()
        ).all()
        
        for task in expired_tasks:
            db.delete(task)
            logger.info(f"Deleted expired AI task {task.id}")
        
        # Clean up old audit logs (keep for 90 days)
        old_logs = db.query(PrivacyAuditLog).filter(
            PrivacyAuditLog.timestamp <= datetime.utcnow() - timedelta(days=90)
        ).all()
        
        for log in old_logs:
            db.delete(log)
        
        db.commit()
        logger.info(f"Cleanup completed: {len(expired_tasks)} tasks, {len(old_logs)} logs")
        
    except Exception as e:
        logger.error(f"Data cleanup failed: {e}")
        db.rollback()
    finally:
        db.close()