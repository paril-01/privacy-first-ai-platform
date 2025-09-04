"""
AI Processing API routes with Luminal integration
"""

from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Dict, Any, List, Union, Optional
import logging
from datetime import datetime

from app.core.database import get_db, AITask, PrivacyAuditLog, User
from app.core.security import verify_token
from app.luminal_integration.service import LuminalService
from app.core.privacy_ml import (
    FederatedLearningCoordinator, DifferentialPrivacyEngine, 
    DifferentialPrivacyConfig, PrivacyBudget, create_privacy_preserving_model,
    calculate_privacy_cost
)

logger = logging.getLogger(__name__)
router = APIRouter()
security = HTTPBearer()

async def get_current_user(token: str = Depends(security), db: Session = Depends(get_db)) -> User:
    """Get current user from token"""
    try:
        payload = verify_token(token.credentials)
        user_id = payload.get("sub")
        if user_id is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token"
            )
        
        user = db.query(User).filter(User.id == int(user_id)).first()
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found"
            )
        
        return user
    except Exception as e:
        logger.error(f"Failed to get current user: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials"
        )

# Pydantic models
class AIProcessingRequest(BaseModel):
    task_type: str
    input_data: Union[List, Dict[str, Any]]
    ai_model_name: Optional[str] = "default"
    privacy_mode: bool = True
    local_processing_preferred: bool = True

class AIProcessingResponse(BaseModel):
    task_id: int
    result: Any
    processing_location: str
    privacy_mode: bool
    processing_time_ms: float

class ModelInfo(BaseModel):
    name: str
    version: str
    privacy_level: str
    device_compatibility: List[str]

async def get_current_user_id(token: str = Depends(security)) -> int:
    """Get current user ID from token"""
    payload = verify_token(token.credentials)
    return int(payload.get("sub"))

@router.post("/process", response_model=AIProcessingResponse)
async def process_ai_task(
    request: AIProcessingRequest,
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
    http_request: Request = None
):
    """Process an AI task with privacy protection"""
    try:
        # Create AI task record
        ai_task = AITask(
            user_id=user_id,
            task_type=request.task_type,
            input_data_hash=str(hash(str(request.input_data))),
            processing_location="backend" if not request.local_processing_preferred else "local",
            status="processing"
        )
        
        db.add(ai_task)
        db.commit()
        db.refresh(ai_task)
        
        # Get Luminal service from app state
        luminal_service = http_request.app.state.luminal_service if http_request else None
        
        if luminal_service and luminal_service.initialized:
            # Process with Luminal
            result = await luminal_service.run_inference(
                model_name=request.ai_model_name or "default",
                input_data=request.input_data
            )
            
            processing_location = "backend"
            processing_time = result.get("processing_time_ms", 0)
            
        else:
            # Mock processing when Luminal is not available
            result = {
                "result": [42.0],  # Mock result
                "processing_time_ms": 15.5
            }
            processing_location = "mock"
            processing_time = 15.5
        
        # Update task status
        ai_task.status = "completed"
        ai_task.completed_at = datetime.utcnow()
        ai_task.processing_location = processing_location
        db.commit()
        
        # Log the processing
        audit_log = PrivacyAuditLog(
            user_id=user_id,
            action="ai_task_processed",
            details={
                "task_id": ai_task.id,
                "task_type": request.task_type,
                "processing_location": processing_location,
                "privacy_mode": request.privacy_mode
            }
        )
        db.add(audit_log)
        db.commit()
        
        logger.info(f"AI task processed for user {user_id}: {ai_task.id}")
        
        return AIProcessingResponse(
            task_id=ai_task.id,
            result=result.get("result", []),
            processing_location=processing_location,
            privacy_mode=request.privacy_mode,
            processing_time_ms=processing_time
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"AI processing failed: {e}")
        if 'ai_task' in locals():
            ai_task.status = "failed"
            db.commit()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="AI processing failed"
        )

@router.get("/models", response_model=List[ModelInfo])
async def list_available_models(
    user_id: int = Depends(get_current_user_id),
    http_request: Request = None
):
    """List available AI models"""
    try:
        luminal_service = http_request.app.state.luminal_service if http_request else None
        
        if luminal_service and luminal_service.initialized:
            models = await luminal_service.list_models()
            return [
                ModelInfo(
                    name=model["name"],
                    version="1.0.0",
                    privacy_level=model.get("privacy_level", "high"),
                    device_compatibility=model.get("metadata", {}).get("device_compatibility", ["cpu"])
                )
                for model in models
            ]
        else:
            # Return mock models when Luminal is not available
            return [
                ModelInfo(
                    name="default",
                    version="1.0.0",
                    privacy_level="high",
                    device_compatibility=["cpu"]
                )
            ]
            
    except Exception as e:
        logger.error(f"Failed to list models: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to list models"
        )

@router.get("/tasks/{task_id}")
async def get_task_status(
    task_id: int,
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):
    """Get AI task status"""
    try:
        task = db.query(AITask).filter(
            AITask.id == task_id,
            AITask.user_id == user_id
        ).first()
        
        if not task:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Task not found"
            )
        
        return {
            "task_id": task.id,
            "status": task.status,
            "task_type": task.task_type,
            "processing_location": task.processing_location,
            "created_at": task.created_at.isoformat(),
            "completed_at": task.completed_at.isoformat() if task.completed_at else None,
            "auto_delete_at": task.auto_delete_at.isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get task status: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get task status"
        )

@router.get("/device-info")
async def get_device_info(
    user_id: int = Depends(get_current_user_id),
    http_request: Request = None
):
    """Get AI processing device information"""
    try:
        luminal_service = http_request.app.state.luminal_service if http_request else None
        
        if luminal_service:
            device_info = await luminal_service.get_device_info()
        else:
            device_info = {
                "device": "cpu",
                "luminal_available": False,
                "cache_size_mb": 0,
                "models_loaded": 0
            }
        
        return device_info
        
    except Exception as e:
        logger.error(f"Failed to get device info: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get device info"
        )

@router.delete("/tasks/{task_id}")
async def delete_task(
    task_id: int,
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):
    """Delete an AI task"""
    try:
        task = db.query(AITask).filter(
            AITask.id == task_id,
            AITask.user_id == user_id
        ).first()
        
        if not task:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Task not found"
            )
        
        db.delete(task)
        db.commit()
        
        # Log the deletion
        audit_log = PrivacyAuditLog(
            user_id=user_id,
            action="ai_task_deleted",
            details={"task_id": task_id}
        )
        db.add(audit_log)
        db.commit()
        
        logger.info(f"AI task deleted: {task_id}")
        
        return {"message": "Task deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete task: {e}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete task"
        )

# Privacy-Preserving ML Endpoints

@router.post("/privacy/create-model")
async def create_private_model(
    model_config: Dict[str, Any],
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a privacy-preserving ML model"""
    try:
        # Add user context to model config
        model_config['user_id'] = current_user.id
        model_config['model_id'] = f"model_{current_user.id}_{int(time.time())}"
        
        # Create privacy-preserving model
        private_model = await create_privacy_preserving_model(model_config)
        
        # Log privacy event
        audit_log = PrivacyAuditLog(
            user_id=current_user.id,
            action="privacy_model_created",
            details={
                "model_id": private_model['model_id'],
                "epsilon": private_model['privacy_config']['epsilon'],
                "delta": private_model['privacy_config']['delta']
            }
        )
        db.add(audit_log)
        db.commit()
        
        logger.info(f"Privacy-preserving model created for user {current_user.id}")
        
        return {
            "message": "Privacy-preserving model created successfully",
            "model": private_model
        }
        
    except Exception as e:
        logger.error(f"Failed to create private model: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create privacy-preserving model"
        )

@router.post("/privacy/differential-privacy")
async def apply_differential_privacy(
    request: Dict[str, Any],
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Apply differential privacy to data"""
    try:
        # Parse request
        data = request.get('data', [])
        epsilon = request.get('epsilon', 1.0)
        delta = request.get('delta', 1e-5)
        sensitivity = request.get('sensitivity', 1.0)
        mechanism = request.get('mechanism', 'laplace')
        
        if not data:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No data provided"
            )
        
        # Convert to numpy array
        import numpy as np
        data_array = np.array(data, dtype=float)
        
        # Create DP configuration
        dp_config = DifferentialPrivacyConfig(
            epsilon=epsilon,
            delta=delta,
            sensitivity=sensitivity,
            noise_mechanism=mechanism
        )
        
        # Create DP engine and budget
        dp_engine = DifferentialPrivacyEngine(dp_config)
        budget = PrivacyBudget(epsilon=epsilon * 10, delta=delta)  # Allow multiple queries
        
        # Apply differential privacy
        private_data = dp_engine.privatize_data(data_array, budget)
        
        if private_data is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Insufficient privacy budget"
            )
        
        # Calculate privacy cost
        privacy_cost = calculate_privacy_cost('differential_privacy', len(data), epsilon)
        
        # Log privacy event
        audit_log = PrivacyAuditLog(
            user_id=current_user.id,
            action="differential_privacy_applied",
            details={
                "epsilon": epsilon,
                "delta": delta,
                "mechanism": mechanism,
                "data_size": len(data),
                "privacy_cost": privacy_cost['total_cost']
            }
        )
        db.add(audit_log)
        db.commit()
        
        logger.info(f"Differential privacy applied for user {current_user.id}")
        
        return {
            "message": "Differential privacy applied successfully",
            "private_data": private_data.tolist(),
            "privacy_cost": privacy_cost,
            "remaining_budget": {
                "epsilon": budget.epsilon - budget.consumed_epsilon,
                "queries": budget.max_queries - budget.query_count
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Differential privacy failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to apply differential privacy"
        )

@router.post("/privacy/federated-learning/start")
async def start_federated_learning(
    request: Dict[str, Any],
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Start a federated learning round"""
    try:
        model_id = request.get('model_id')
        participants = request.get('participants', [])
        
        if not model_id or not participants:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Model ID and participants required"
            )
        
        # Create federated learning coordinator
        coordinator = FederatedLearningCoordinator()
        
        # Start training round
        result = await coordinator.coordinate_training_round(model_id, participants)
        
        if result is None:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to coordinate federated learning round"
            )
        
        # Log privacy event
        audit_log = PrivacyAuditLog(
            user_id=current_user.id,
            action="federated_learning_started",
            details={
                "model_id": model_id,
                "participants": len(participants),
                "round_id": result['round_id']
            }
        )
        db.add(audit_log)
        db.commit()
        
        logger.info(f"Federated learning started for user {current_user.id}")
        
        return {
            "message": "Federated learning round started",
            "result": result
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Federated learning failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to start federated learning"
        )

@router.get("/privacy/budget/{user_id}")
async def get_privacy_budget(
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get privacy budget information"""
    try:
        # Only allow users to see their own budget or admin users
        if current_user.id != user_id and not getattr(current_user, 'is_admin', False):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied"
            )
        
        # Mock privacy budget calculation
        # In production, this would be stored in database
        total_epsilon = 10.0
        consumed_epsilon = 2.5  # Mock consumed amount
        total_queries = 1000
        used_queries = 25  # Mock used queries
        
        budget_info = {
            "user_id": user_id,
            "total_epsilon": total_epsilon,
            "consumed_epsilon": consumed_epsilon,
            "remaining_epsilon": total_epsilon - consumed_epsilon,
            "total_queries": total_queries,
            "used_queries": used_queries,
            "remaining_queries": total_queries - used_queries,
            "budget_percentage": ((total_epsilon - consumed_epsilon) / total_epsilon) * 100
        }
        
        return {
            "message": "Privacy budget retrieved successfully",
            "budget": budget_info
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get privacy budget: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve privacy budget"
        )

@router.post("/privacy/secure-aggregation")
async def secure_aggregation(
    request: Dict[str, Any],
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Perform secure aggregation of model updates"""
    try:
        updates = request.get('updates', [])
        aggregation_type = request.get('type', 'mean')
        
        if not updates:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No updates provided for aggregation"
            )
        
        # Convert updates to numpy arrays
        import numpy as np
        update_arrays = [np.array(update, dtype=float) for update in updates]
        
        # Perform aggregation
        if aggregation_type == 'mean':
            aggregated = np.mean(update_arrays, axis=0)
        elif aggregation_type == 'sum':
            aggregated = np.sum(update_arrays, axis=0)
        elif aggregation_type == 'weighted_mean':
            weights = request.get('weights', [1.0] * len(updates))
            weighted_sum = np.average(update_arrays, axis=0, weights=weights)
            aggregated = weighted_sum
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported aggregation type: {aggregation_type}"
            )
        
        # Apply differential privacy to aggregated result
        dp_config = DifferentialPrivacyConfig(epsilon=1.0, delta=1e-5)
        dp_engine = DifferentialPrivacyEngine(dp_config)
        budget = PrivacyBudget(epsilon=1.0, delta=1e-5)
        
        private_result = dp_engine.privatize_data(aggregated, budget)
        
        # Log privacy event
        audit_log = PrivacyAuditLog(
            user_id=current_user.id,
            action="secure_aggregation_performed",
            details={
                "aggregation_type": aggregation_type,
                "num_updates": len(updates),
                "result_shape": aggregated.shape
            }
        )
        db.add(audit_log)
        db.commit()
        
        logger.info(f"Secure aggregation performed for user {current_user.id}")
        
        return {
            "message": "Secure aggregation completed",
            "aggregated_result": private_result.tolist() if private_result is not None else None,
            "aggregation_type": aggregation_type,
            "num_participants": len(updates)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Secure aggregation failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to perform secure aggregation"
        )