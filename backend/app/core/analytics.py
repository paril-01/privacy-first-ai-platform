#!/usr/bin/env python3
"""
Privacy-Safe Analytics System
Implements anonymized usage analytics without collecting personal data
"""

import hashlib
import json
import time
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, asdict
from enum import Enum
import asyncio
from collections import defaultdict, deque

from .logging_config import get_logger
from .database import get_db
from sqlalchemy.orm import Session
from sqlalchemy import Column, Integer, String, DateTime, JSON, Float
from sqlalchemy.ext.declarative import declarative_base

logger = get_logger(__name__)

Base = declarative_base()

class EventType(Enum):
    """Analytics event types"""
    USER_ACTION = "user_action"
    SYSTEM_PERFORMANCE = "system_performance"
    ERROR_OCCURRENCE = "error_occurrence"
    FEATURE_USAGE = "feature_usage"
    API_CALL = "api_call"

@dataclass
class AnalyticsEvent:
    """Privacy-safe analytics event"""
    event_type: EventType
    category: str
    action: str
    timestamp: datetime
    session_hash: str  # Anonymized session identifier
    metadata: Dict[str, Any]
    performance_metrics: Optional[Dict[str, float]] = None

class AnalyticsRecord(Base):
    """Database model for analytics records"""
    __tablename__ = "analytics_records"
    
    id = Column(Integer, primary_key=True, index=True)
    event_type = Column(String, nullable=False)
    category = Column(String, nullable=False)
    action = Column(String, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow)
    session_hash = Column(String, nullable=False)
    event_metadata = Column(JSON)
    performance_metrics = Column(JSON)

class PrivacySafeAnalytics:
    """Privacy-safe analytics system"""
    
    def __init__(self):
        self.event_buffer = deque(maxlen=1000)  # Buffer for batch processing
        self.session_cache = {}  # Cache for session hashes
        self.aggregated_metrics = defaultdict(lambda: defaultdict(int))
        self.performance_metrics = defaultdict(list)
        self.batch_size = 50
        self.flush_interval = 300  # 5 minutes
        self.last_flush = time.time()
        
    def generate_session_hash(self, user_id: Optional[str], ip_address: str, user_agent: str) -> str:
        """Generate anonymized session hash"""
        # Create a hash that can't be traced back to individual users
        session_data = f"{user_id or 'anonymous'}:{ip_address}:{user_agent}:{datetime.now().date()}"
        return hashlib.sha256(session_data.encode()).hexdigest()[:16]
    
    def track_event(
        self,
        event_type: EventType,
        category: str,
        action: str,
        session_hash: str,
        metadata: Optional[Dict[str, Any]] = None,
        performance_metrics: Optional[Dict[str, float]] = None
    ):
        """Track an analytics event"""
        try:
            # Sanitize metadata to remove any PII
            safe_metadata = self._sanitize_metadata(metadata or {})
            
            event = AnalyticsEvent(
                event_type=event_type,
                category=category,
                action=action,
                timestamp=datetime.utcnow(),
                session_hash=session_hash,
                metadata=safe_metadata,
                performance_metrics=performance_metrics
            )
            
            # Add to buffer for batch processing
            self.event_buffer.append(event)
            
            # Update real-time aggregations
            self._update_aggregations(event)
            
            # Flush if buffer is full or time interval reached
            if len(self.event_buffer) >= self.batch_size or \
               time.time() - self.last_flush > self.flush_interval:
                asyncio.create_task(self._flush_events())
                
        except Exception as e:
            logger.error(f"Failed to track analytics event: {e}")
    
    def track_api_call(
        self,
        endpoint: str,
        method: str,
        status_code: int,
        response_time_ms: float,
        session_hash: str,
        error_type: Optional[str] = None
    ):
        """Track API call analytics"""
        metadata = {
            "endpoint": self._anonymize_endpoint(endpoint),
            "method": method,
            "status_code": status_code,
            "error_type": error_type
        }
        
        performance_metrics = {
            "response_time_ms": response_time_ms
        }
        
        self.track_event(
            EventType.API_CALL,
            "api",
            f"{method}_{status_code}",
            session_hash,
            metadata,
            performance_metrics
        )
    
    def track_feature_usage(
        self,
        feature_name: str,
        action: str,
        session_hash: str,
        success: bool = True,
        metadata: Optional[Dict[str, Any]] = None
    ):
        """Track feature usage"""
        safe_metadata = self._sanitize_metadata(metadata or {})
        safe_metadata["success"] = success
        
        self.track_event(
            EventType.FEATURE_USAGE,
            "feature",
            f"{feature_name}_{action}",
            session_hash,
            safe_metadata
        )
    
    def track_performance(
        self,
        component: str,
        metric_name: str,
        value: float,
        session_hash: str,
        metadata: Optional[Dict[str, Any]] = None
    ):
        """Track performance metrics"""
        performance_metrics = {metric_name: value}
        
        self.track_event(
            EventType.SYSTEM_PERFORMANCE,
            "performance",
            component,
            session_hash,
            metadata,
            performance_metrics
        )
        
        # Store for aggregation
        self.performance_metrics[f"{component}_{metric_name}"].append(value)
        
        # Keep only recent metrics (last 1000 data points)
        if len(self.performance_metrics[f"{component}_{metric_name}"]) > 1000:
            self.performance_metrics[f"{component}_{metric_name}"] = \
                self.performance_metrics[f"{component}_{metric_name}"][-1000:]
    
    def track_error(
        self,
        error_type: str,
        error_category: str,
        session_hash: str,
        metadata: Optional[Dict[str, Any]] = None
    ):
        """Track error occurrences"""
        safe_metadata = self._sanitize_metadata(metadata or {})
        
        self.track_event(
            EventType.ERROR_OCCURRENCE,
            "error",
            f"{error_category}_{error_type}",
            session_hash,
            safe_metadata
        )
    
    def get_usage_statistics(self, hours: int = 24) -> Dict[str, Any]:
        """Get anonymized usage statistics"""
        try:
            cutoff_time = datetime.utcnow() - timedelta(hours=hours)
            
            # Get aggregated data from database
            db = next(get_db())
            records = db.query(AnalyticsRecord).filter(
                AnalyticsRecord.timestamp >= cutoff_time
            ).all()
            
            stats = {
                "time_period_hours": hours,
                "total_events": len(records),
                "event_types": defaultdict(int),
                "categories": defaultdict(int),
                "top_actions": defaultdict(int),
                "performance_summary": {},
                "error_summary": defaultdict(int)
            }
            
            for record in records:
                stats["event_types"][record.event_type] += 1
                stats["categories"][record.category] += 1
                stats["top_actions"][record.action] += 1
                
                if record.event_type == "error_occurrence":
                    error_type = record.metadata.get("error_type", "unknown")
                    stats["error_summary"][error_type] += 1
            
            # Add performance metrics
            for metric_name, values in self.performance_metrics.items():
                if values:
                    stats["performance_summary"][metric_name] = {
                        "avg": sum(values) / len(values),
                        "min": min(values),
                        "max": max(values),
                        "count": len(values)
                    }
            
            return dict(stats)
            
        except Exception as e:
            logger.error(f"Failed to get usage statistics: {e}")
            return {}
    
    def get_system_health_metrics(self) -> Dict[str, Any]:
        """Get system health metrics"""
        try:
            recent_events = list(self.event_buffer)[-100:]  # Last 100 events
            
            error_count = sum(1 for event in recent_events 
                            if event.event_type == EventType.ERROR_OCCURRENCE)
            
            api_events = [event for event in recent_events 
                         if event.event_type == EventType.API_CALL]
            
            avg_response_time = 0
            if api_events:
                response_times = [
                    event.performance_metrics.get("response_time_ms", 0)
                    for event in api_events
                    if event.performance_metrics
                ]
                if response_times:
                    avg_response_time = sum(response_times) / len(response_times)
            
            return {
                "error_rate": error_count / max(len(recent_events), 1),
                "avg_response_time_ms": avg_response_time,
                "active_sessions": len(set(event.session_hash for event in recent_events)),
                "events_per_minute": len(recent_events) / max(1, 
                    (time.time() - self.last_flush) / 60),
                "buffer_utilization": len(self.event_buffer) / self.event_buffer.maxlen
            }
            
        except Exception as e:
            logger.error(f"Failed to get system health metrics: {e}")
            return {}
    
    async def _flush_events(self):
        """Flush buffered events to database"""
        if not self.event_buffer:
            return
        
        try:
            db = next(get_db())
            
            # Convert events to database records
            records = []
            while self.event_buffer:
                event = self.event_buffer.popleft()
                record = AnalyticsRecord(
                    event_type=event.event_type.value,
                    category=event.category,
                    action=event.action,
                    timestamp=event.timestamp,
                    session_hash=event.session_hash,
                    metadata=event.metadata,
                    performance_metrics=event.performance_metrics
                )
                records.append(record)
            
            # Batch insert
            db.add_all(records)
            db.commit()
            
            self.last_flush = time.time()
            logger.info(f"Flushed {len(records)} analytics events to database")
            
        except Exception as e:
            logger.error(f"Failed to flush analytics events: {e}")
            # Put events back in buffer if flush failed
            for record in records:
                if len(self.event_buffer) < self.event_buffer.maxlen:
                    event = AnalyticsEvent(
                        event_type=EventType(record.event_type),
                        category=record.category,
                        action=record.action,
                        timestamp=record.timestamp,
                        session_hash=record.session_hash,
                        metadata=record.metadata,
                        performance_metrics=record.performance_metrics
                    )
                    self.event_buffer.append(event)
    
    def _sanitize_metadata(self, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """Remove PII from metadata"""
        sanitized = {}
        
        # List of keys that might contain PII
        pii_keys = {
            'email', 'phone', 'name', 'address', 'ip', 'user_id',
            'username', 'password', 'token', 'key', 'secret'
        }
        
        for key, value in metadata.items():
            key_lower = key.lower()
            
            # Skip PII fields
            if any(pii_key in key_lower for pii_key in pii_keys):
                continue
            
            # Sanitize string values
            if isinstance(value, str):
                # Remove potential email addresses
                if '@' in value and '.' in value:
                    continue
                # Truncate long strings
                if len(value) > 100:
                    value = value[:100] + "..."
            
            sanitized[key] = value
        
        return sanitized
    
    def _anonymize_endpoint(self, endpoint: str) -> str:
        """Anonymize API endpoints to remove user-specific data"""
        # Replace user IDs and other identifiers with placeholders
        import re
        
        # Replace UUIDs
        endpoint = re.sub(r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}', 
                         '{uuid}', endpoint, flags=re.IGNORECASE)
        
        # Replace numeric IDs
        endpoint = re.sub(r'/\d+/', '/{id}/', endpoint)
        endpoint = re.sub(r'/\d+$', '/{id}', endpoint)
        
        return endpoint
    
    def _update_aggregations(self, event: AnalyticsEvent):
        """Update real-time aggregations"""
        key = f"{event.category}_{event.action}"
        self.aggregated_metrics[key]["count"] += 1
        self.aggregated_metrics[key]["last_seen"] = event.timestamp.isoformat()

# Global analytics instance
_analytics_instance = None

def get_analytics() -> PrivacySafeAnalytics:
    """Get global analytics instance"""
    global _analytics_instance
    if _analytics_instance is None:
        _analytics_instance = PrivacySafeAnalytics()
    return _analytics_instance