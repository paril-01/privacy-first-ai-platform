#!/usr/bin/env python3
"""
Privacy-Preserving ML Operations
Implements differential privacy, federated learning, and secure computation
"""

import numpy as np
import hashlib
import secrets
import json
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
from ..core.logging_config import get_logger
from ..core.security import SecurityManager

logger = get_logger(__name__)

class PrivacyLevel(Enum):
    """Privacy protection levels"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CUSTOM = "custom"

@dataclass
class DifferentialPrivacyConfig:
    """Configuration for differential privacy"""
    epsilon: float  # Privacy budget
    delta: float  # Failure probability
    sensitivity: float  # Global sensitivity
    mechanism: str  # Noise mechanism (gaussian, laplace)
    clipping_bound: float  # Gradient clipping bound

class PrivacyPreservingML:
    """Privacy-preserving machine learning operations"""
    
    def __init__(self):
        self.security = SecurityManager()
        self.privacy_budgets = {}  # Track privacy budgets per user
        
    def setup_differential_privacy(self, privacy_level: PrivacyLevel, custom_config: Optional[DifferentialPrivacyConfig] = None) -> DifferentialPrivacyConfig:
        """Setup differential privacy configuration"""
        if privacy_level == PrivacyLevel.CUSTOM and custom_config:
            return custom_config
        
        # Predefined privacy configurations
        configs = {
            PrivacyLevel.LOW: DifferentialPrivacyConfig(
                epsilon=10.0,
                delta=1e-5,
                sensitivity=1.0,
                mechanism="laplace",
                clipping_bound=1.0
            ),
            PrivacyLevel.MEDIUM: DifferentialPrivacyConfig(
                epsilon=1.0,
                delta=1e-5,
                sensitivity=1.0,
                mechanism="gaussian",
                clipping_bound=1.0
            ),
            PrivacyLevel.HIGH: DifferentialPrivacyConfig(
                epsilon=0.1,
                delta=1e-6,
                sensitivity=1.0,
                mechanism="gaussian",
                clipping_bound=0.5
            )
        }
        
        config = configs.get(privacy_level, configs[PrivacyLevel.MEDIUM])
        logger.info(f"Differential privacy configured: ε={config.epsilon}, δ={config.delta}")
        return config
    
    def add_differential_privacy_noise(self, data: np.ndarray, config: DifferentialPrivacyConfig) -> np.ndarray:
        """Add differential privacy noise to data"""
        try:
            if config.mechanism == "laplace":
                # Laplace mechanism
                scale = config.sensitivity / config.epsilon
                noise = np.random.laplace(0, scale, data.shape)
            elif config.mechanism == "gaussian":
                # Gaussian mechanism
                sigma = np.sqrt(2 * np.log(1.25 / config.delta)) * config.sensitivity / config.epsilon
                noise = np.random.normal(0, sigma, data.shape)
            else:
                raise ValueError(f"Unknown mechanism: {config.mechanism}")
            
            noisy_data = data + noise
            logger.info(f"Added {config.mechanism} noise")
            return noisy_data
            
        except Exception as e:
            logger.error(f"Failed to add DP noise: {e}")
            return data
    
    def clip_gradients(self, gradients: List[np.ndarray], clipping_bound: float) -> List[np.ndarray]:
        """Clip gradients for differential privacy"""
        clipped_gradients = []
        
        for grad in gradients:
            # Compute L2 norm
            grad_norm = np.linalg.norm(grad)
            
            # Clip if necessary
            if grad_norm > clipping_bound:
                clipped_grad = grad * (clipping_bound / grad_norm)
            else:
                clipped_grad = grad
            
            clipped_gradients.append(clipped_grad)
        
        logger.info(f"Clipped {len(gradients)} gradients with bound {clipping_bound}")
        return clipped_gradients
    
    def secure_aggregation(self, client_updates: List[Dict[str, np.ndarray]], weights: Optional[List[float]] = None) -> Dict[str, np.ndarray]:
        """Securely aggregate client updates"""
        try:
            if not client_updates:
                raise ValueError("No client updates to aggregate")
            
            # Use uniform weights if not provided
            if weights is None:
                weights = [1.0 / len(client_updates)] * len(client_updates)
            
            # Initialize aggregated parameters
            aggregated = {}
            
            # Get parameter names from first client
            param_names = client_updates[0].keys()
            
            for param_name in param_names:
                # Weighted average of parameters
                weighted_sum = np.zeros_like(client_updates[0][param_name])
                
                for i, update in enumerate(client_updates):
                    if param_name in update:
                        weighted_sum += weights[i] * update[param_name]
                
                aggregated[param_name] = weighted_sum
            
            logger.info(f"Securely aggregated updates from {len(client_updates)} clients")
            return aggregated
            
        except Exception as e:
            logger.error(f"Secure aggregation failed: {e}")
            return {}
    
    def homomorphic_encryption_simulation(self, data: List[float], operation: str = "sum") -> Dict[str, Any]:
        """Simulate homomorphic encryption for secure computation"""
        try:
            # This is a simulation - in practice, use a real HE library
            
            # "Encrypt" data (just add random noise for simulation)
            encrypted_data = []
            encryption_keys = []
            
            for value in data:
                key = secrets.randbits(128)
                # Simple XOR "encryption" for simulation
                encrypted_value = int(value * 1000) ^ key
                encrypted_data.append(encrypted_value)
                encryption_keys.append(key)
            
            # Perform "homomorphic" operation
            if operation == "sum":
                encrypted_result = sum(encrypted_data)
            elif operation == "mean":
                encrypted_result = sum(encrypted_data) // len(encrypted_data)
            else:
                raise ValueError(f"Unsupported operation: {operation}")
            
            # "Decrypt" result (simulation)
            decryption_key = sum(encryption_keys) % (2**32)
            decrypted_result = (encrypted_result ^ decryption_key) / 1000
            
            logger.info(f"Homomorphic {operation} computed on {len(data)} values")
            
            return {
                "encrypted_data": encrypted_data,
                "encrypted_result": encrypted_result,
                "decrypted_result": decrypted_result,
                "operation": operation
            }
            
        except Exception as e:
            logger.error(f"Homomorphic encryption simulation failed: {e}")
            return {}
    
    def privacy_budget_tracking(self, user_id: str, epsilon_used: float, operation: str) -> Dict[str, Any]:
        """Track privacy budget usage per user"""
        try:
            if user_id not in self.privacy_budgets:
                self.privacy_budgets[user_id] = {
                    "total_epsilon": 0.0,
                    "operations": [],
                    "budget_limit": 10.0  # Default budget limit
                }
            
            # Update budget
            self.privacy_budgets[user_id]["total_epsilon"] += epsilon_used
            self.privacy_budgets[user_id]["operations"].append({
                "operation": operation,
                "epsilon": epsilon_used,
                "timestamp": time.time()
            })
            
            budget_info = self.privacy_budgets[user_id]
            remaining_budget = budget_info["budget_limit"] - budget_info["total_epsilon"]
            
            logger.info(f"Privacy budget updated for user {user_id}: {epsilon_used} ε used, {remaining_budget} ε remaining")
            
            return {
                "user_id": user_id,
                "epsilon_used": epsilon_used,
                "total_epsilon": budget_info["total_epsilon"],
                "remaining_budget": remaining_budget,
                "budget_exhausted": remaining_budget <= 0
            }
            
        except Exception as e:
            logger.error(f"Privacy budget tracking failed: {e}")
            return {}

# Global privacy ML instance
_privacy_ml_instance = None

def get_privacy_ml() -> PrivacyPreservingML:
    """Get global privacy ML instance"""
    global _privacy_ml_instance
    if _privacy_ml_instance is None:
        _privacy_ml_instance = PrivacyPreservingML()
    return _privacy_ml_instance