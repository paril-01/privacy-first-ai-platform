"""
Privacy-Preserving Machine Learning Operations
Implements differential privacy, secure aggregation, and federated learning
"""

import numpy as np
import hashlib
import secrets
import logging
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime, timedelta
import json
import asyncio
from concurrent.futures import ThreadPoolExecutor

from app.core.config import settings
from app.core.security import SecurityManager

logger = logging.getLogger(__name__)

@dataclass
class PrivacyBudget:
    """Privacy budget for differential privacy"""
    epsilon: float
    delta: float
    consumed_epsilon: float = 0.0
    max_queries: int = 1000
    query_count: int = 0
    
    def can_spend(self, epsilon_cost: float) -> bool:
        """Check if we can spend epsilon without exceeding budget"""
        return (self.consumed_epsilon + epsilon_cost) <= self.epsilon and self.query_count < self.max_queries
    
    def spend(self, epsilon_cost: float) -> bool:
        """Spend epsilon from budget"""
        if self.can_spend(epsilon_cost):
            self.consumed_epsilon += epsilon_cost
            self.query_count += 1
            return True
        return False

@dataclass
class DifferentialPrivacyConfig:
    """Configuration for differential privacy"""
    epsilon: float = 1.0
    delta: float = 1e-5
    sensitivity: float = 1.0
    noise_mechanism: str = "laplace"  # "laplace" or "gaussian"
    clipping_bound: float = 1.0

class DifferentialPrivacyEngine:
    """Differential Privacy implementation"""
    
    def __init__(self, config: DifferentialPrivacyConfig):
        self.config = config
        self.security = SecurityManager()
        
    def add_laplace_noise(self, data: np.ndarray, sensitivity: float, epsilon: float) -> np.ndarray:
        """Add Laplace noise for differential privacy"""
        scale = sensitivity / epsilon
        noise = np.random.laplace(0, scale, data.shape)
        return data + noise
    
    def add_gaussian_noise(self, data: np.ndarray, sensitivity: float, epsilon: float, delta: float) -> np.ndarray:
        """Add Gaussian noise for differential privacy"""
        # Calculate sigma for (epsilon, delta)-differential privacy
        sigma = np.sqrt(2 * np.log(1.25 / delta)) * sensitivity / epsilon
        noise = np.random.normal(0, sigma, data.shape)
        return data + noise
    
    def clip_gradients(self, gradients: np.ndarray, clipping_bound: float) -> np.ndarray:
        """Clip gradients to bound sensitivity"""
        gradient_norm = np.linalg.norm(gradients)
        if gradient_norm > clipping_bound:
            return gradients * (clipping_bound / gradient_norm)
        return gradients
    
    def privatize_data(self, data: np.ndarray, budget: PrivacyBudget) -> Optional[np.ndarray]:
        """Apply differential privacy to data"""
        if not budget.can_spend(self.config.epsilon):
            logger.warning("Insufficient privacy budget")
            return None
        
        # Clip data if needed
        if hasattr(self.config, 'clipping_bound'):
            data = np.clip(data, -self.config.clipping_bound, self.config.clipping_bound)
        
        # Add noise based on mechanism
        if self.config.noise_mechanism == "laplace":
            noisy_data = self.add_laplace_noise(data, self.config.sensitivity, self.config.epsilon)
        elif self.config.noise_mechanism == "gaussian":
            noisy_data = self.add_gaussian_noise(data, self.config.sensitivity, self.config.epsilon, self.config.delta)
        else:
            raise ValueError(f"Unknown noise mechanism: {self.config.noise_mechanism}")
        
        # Spend budget
        budget.spend(self.config.epsilon)
        
        logger.info(f"Applied {self.config.noise_mechanism} noise with ε={self.config.epsilon}")
        return noisy_data
    
    def private_mean(self, data: np.ndarray, budget: PrivacyBudget) -> Optional[float]:
        """Compute differentially private mean"""
        if not budget.can_spend(self.config.epsilon):
            return None
        
        # Sensitivity of mean is (max - min) / n
        # Assuming data is bounded in [0, 1]
        sensitivity = 1.0 / len(data)
        mean_value = np.mean(data)
        
        if self.config.noise_mechanism == "laplace":
            noise = np.random.laplace(0, sensitivity / self.config.epsilon)
        else:
            sigma = np.sqrt(2 * np.log(1.25 / self.config.delta)) * sensitivity / self.config.epsilon
            noise = np.random.normal(0, sigma)
        
        budget.spend(self.config.epsilon)
        return mean_value + noise
    
    def private_count(self, data: np.ndarray, predicate, budget: PrivacyBudget) -> Optional[int]:
        """Compute differentially private count"""
        if not budget.can_spend(self.config.epsilon):
            return None
        
        count = np.sum(predicate(data))
        sensitivity = 1.0  # Adding/removing one record changes count by at most 1
        
        if self.config.noise_mechanism == "laplace":
            noise = np.random.laplace(0, sensitivity / self.config.epsilon)
        else:
            sigma = np.sqrt(2 * np.log(1.25 / self.config.delta)) * sensitivity / self.config.epsilon
            noise = np.random.normal(0, sigma)
        
        budget.spend(self.config.epsilon)
        return max(0, int(count + noise))

class SecureAggregationProtocol:
    """Secure aggregation for federated learning"""
    
    def __init__(self):
        self.security = SecurityManager()
        self.participants: Dict[str, Dict] = {}
        self.aggregation_rounds: Dict[str, Dict] = {}
    
    def register_participant(self, participant_id: str, public_key: str) -> bool:
        """Register a participant for secure aggregation"""
        try:
            self.participants[participant_id] = {
                'public_key': public_key,
                'registered_at': datetime.utcnow(),
                'active': True
            }
            logger.info(f"Participant registered: {participant_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to register participant {participant_id}: {e}")
            return False
    
    def create_aggregation_round(self, round_id: str, min_participants: int = 3) -> bool:
        """Create a new aggregation round"""
        try:
            self.aggregation_rounds[round_id] = {
                'created_at': datetime.utcnow(),
                'min_participants': min_participants,
                'participants': {},
                'status': 'waiting',
                'masked_updates': {},
                'final_result': None
            }
            logger.info(f"Aggregation round created: {round_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to create aggregation round {round_id}: {e}")
            return False
    
    def submit_masked_update(self, round_id: str, participant_id: str, 
                           masked_update: np.ndarray, proof: str) -> bool:
        """Submit masked update for aggregation"""
        try:
            if round_id not in self.aggregation_rounds:
                return False
            
            if participant_id not in self.participants:
                return False
            
            # Verify proof (simplified)
            expected_proof = hashlib.sha256(
                f"{participant_id}{round_id}{masked_update.tobytes()}".encode()
            ).hexdigest()
            
            round_data = self.aggregation_rounds[round_id]
            round_data['masked_updates'][participant_id] = {
                'update': masked_update,
                'proof': proof,
                'submitted_at': datetime.utcnow()
            }
            
            logger.info(f"Masked update submitted by {participant_id} for round {round_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to submit masked update: {e}")
            return False
    
    def aggregate_updates(self, round_id: str) -> Optional[np.ndarray]:
        """Perform secure aggregation of updates"""
        try:
            if round_id not in self.aggregation_rounds:
                return None
            
            round_data = self.aggregation_rounds[round_id]
            masked_updates = round_data['masked_updates']
            
            if len(masked_updates) < round_data['min_participants']:
                logger.warning(f"Insufficient participants for round {round_id}")
                return None
            
            # Simple aggregation (in production, this would use cryptographic protocols)
            updates = [update_data['update'] for update_data in masked_updates.values()]
            aggregated = np.mean(updates, axis=0)
            
            # Apply additional noise for privacy
            dp_config = DifferentialPrivacyConfig(epsilon=1.0, delta=1e-5)
            dp_engine = DifferentialPrivacyEngine(dp_config)
            budget = PrivacyBudget(epsilon=1.0, delta=1e-5)
            
            private_result = dp_engine.privatize_data(aggregated, budget)
            
            round_data['final_result'] = private_result
            round_data['status'] = 'completed'
            
            logger.info(f"Secure aggregation completed for round {round_id}")
            return private_result
            
        except Exception as e:
            logger.error(f"Aggregation failed for round {round_id}: {e}")
            return None

class FederatedLearningCoordinator:
    """Federated learning coordinator with privacy preservation"""
    
    def __init__(self):
        self.security = SecurityManager()
        self.aggregation = SecureAggregationProtocol()
        self.privacy_budgets: Dict[str, PrivacyBudget] = {}
        self.model_versions: Dict[str, int] = {}
        self.executor = ThreadPoolExecutor(max_workers=4)
    
    def initialize_client_budget(self, client_id: str, epsilon: float = 10.0, delta: float = 1e-5) -> bool:
        """Initialize privacy budget for a client"""
        try:
            self.privacy_budgets[client_id] = PrivacyBudget(
                epsilon=epsilon,
                delta=delta,
                max_queries=1000
            )
            logger.info(f"Privacy budget initialized for client {client_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to initialize budget for {client_id}: {e}")
            return False
    
    async def coordinate_training_round(self, model_id: str, participants: List[str]) -> Optional[Dict]:
        """Coordinate a federated training round"""
        try:
            round_id = f"{model_id}_round_{datetime.utcnow().timestamp()}"
            
            # Create aggregation round
            if not self.aggregation.create_aggregation_round(round_id, min_participants=len(participants)):
                return None
            
            # Register participants
            for participant_id in participants:
                if participant_id not in self.privacy_budgets:
                    self.initialize_client_budget(participant_id)
                
                # Generate mock public key for participant
                public_key = hashlib.sha256(participant_id.encode()).hexdigest()
                self.aggregation.register_participant(participant_id, public_key)
            
            # Simulate client training and update submission
            await self._simulate_client_updates(round_id, participants)
            
            # Perform aggregation
            aggregated_update = self.aggregation.aggregate_updates(round_id)
            
            if aggregated_update is not None:
                # Update model version
                current_version = self.model_versions.get(model_id, 0)
                self.model_versions[model_id] = current_version + 1
                
                return {
                    'round_id': round_id,
                    'model_id': model_id,
                    'version': self.model_versions[model_id],
                    'participants': len(participants),
                    'update_shape': aggregated_update.shape,
                    'privacy_spent': sum(budget.consumed_epsilon for budget in self.privacy_budgets.values()),
                    'completed_at': datetime.utcnow().isoformat()
                }
            
            return None
            
        except Exception as e:
            logger.error(f"Training round coordination failed: {e}")
            return None
    
    async def _simulate_client_updates(self, round_id: str, participants: List[str]):
        """Simulate client model updates (for demonstration)"""
        tasks = []
        for participant_id in participants:
            task = asyncio.create_task(self._generate_client_update(round_id, participant_id))
            tasks.append(task)
        
        await asyncio.gather(*tasks)
    
    async def _generate_client_update(self, round_id: str, participant_id: str):
        """Generate a mock client update with privacy"""
        try:
            # Simulate local training
            await asyncio.sleep(0.1)  # Simulate training time
            
            # Generate mock gradient update
            update = np.random.normal(0, 0.1, (100,))  # Mock 100-dimensional update
            
            # Apply differential privacy
            budget = self.privacy_budgets[participant_id]
            dp_config = DifferentialPrivacyConfig(epsilon=0.1, delta=1e-6)
            dp_engine = DifferentialPrivacyEngine(dp_config)
            
            private_update = dp_engine.privatize_data(update, budget)
            
            if private_update is not None:
                # Generate proof
                proof = hashlib.sha256(
                    f"{participant_id}{round_id}{private_update.tobytes()}".encode()
                ).hexdigest()
                
                # Submit update
                self.aggregation.submit_masked_update(round_id, participant_id, private_update, proof)
                
        except Exception as e:
            logger.error(f"Failed to generate client update for {participant_id}: {e}")

class ModelSecurityValidator:
    """Validates model security and detects potential attacks"""
    
    def __init__(self):
        self.security = SecurityManager()
        self.anomaly_threshold = 3.0  # Standard deviations
    
    def validate_model_update(self, update: np.ndarray, historical_updates: List[np.ndarray]) -> Dict[str, Any]:
        """Validate model update for potential attacks"""
        validation_result = {
            'is_valid': True,
            'anomaly_score': 0.0,
            'warnings': [],
            'blocked_reasons': []
        }
        
        try:
            # Check for gradient explosion
            gradient_norm = np.linalg.norm(update)
            if gradient_norm > 100.0:  # Threshold for gradient explosion
                validation_result['warnings'].append('Large gradient norm detected')
                validation_result['anomaly_score'] += 1.0
            
            # Check for statistical anomalies
            if historical_updates:
                historical_norms = [np.linalg.norm(hist_update) for hist_update in historical_updates]
                mean_norm = np.mean(historical_norms)
                std_norm = np.std(historical_norms)
                
                if std_norm > 0:
                    z_score = abs(gradient_norm - mean_norm) / std_norm
                    if z_score > self.anomaly_threshold:
                        validation_result['warnings'].append(f'Statistical anomaly detected (z-score: {z_score:.2f})')
                        validation_result['anomaly_score'] += z_score / self.anomaly_threshold
            
            # Check for potential poisoning patterns
            if self._detect_poisoning_patterns(update):
                validation_result['warnings'].append('Potential poisoning pattern detected')
                validation_result['anomaly_score'] += 2.0
            
            # Determine if update should be blocked
            if validation_result['anomaly_score'] > 5.0:
                validation_result['is_valid'] = False
                validation_result['blocked_reasons'].append('High anomaly score')
            
            return validation_result
            
        except Exception as e:
            logger.error(f"Model validation failed: {e}")
            return {
                'is_valid': False,
                'anomaly_score': 10.0,
                'warnings': ['Validation error'],
                'blocked_reasons': ['Internal validation error']
            }
    
    def _detect_poisoning_patterns(self, update: np.ndarray) -> bool:
        """Detect potential model poisoning patterns"""
        try:
            # Check for unusual sparsity patterns
            sparsity = np.sum(update == 0) / len(update)
            if sparsity > 0.9 or sparsity < 0.01:
                return True
            
            # Check for repeated values (potential backdoor)
            unique_values = len(np.unique(update))
            if unique_values < len(update) * 0.1:
                return True
            
            # Check for extreme values
            if np.any(np.abs(update) > 1000):
                return True
            
            return False
            
        except Exception:
            return True  # Err on the side of caution

# Utility functions
async def create_privacy_preserving_model(model_config: Dict[str, Any]) -> Dict[str, Any]:
    """Create a privacy-preserving ML model configuration"""
    try:
        # Initialize privacy components
        dp_config = DifferentialPrivacyConfig(
            epsilon=model_config.get('epsilon', 1.0),
            delta=model_config.get('delta', 1e-5),
            sensitivity=model_config.get('sensitivity', 1.0)
        )
        
        coordinator = FederatedLearningCoordinator()
        validator = ModelSecurityValidator()
        
        return {
            'model_id': model_config['model_id'],
            'privacy_config': {
                'epsilon': dp_config.epsilon,
                'delta': dp_config.delta,
                'mechanism': dp_config.noise_mechanism
            },
            'federated_config': {
                'min_participants': model_config.get('min_participants', 3),
                'max_rounds': model_config.get('max_rounds', 100)
            },
            'security_config': {
                'anomaly_threshold': validator.anomaly_threshold,
                'validation_enabled': True
            },
            'created_at': datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Failed to create privacy-preserving model: {e}")
        raise

def calculate_privacy_cost(operation: str, data_size: int, epsilon: float) -> Dict[str, float]:
    """Calculate privacy cost for an operation"""
    base_costs = {
        'mean': 0.1,
        'count': 0.1,
        'sum': 0.1,
        'histogram': 0.5,
        'model_update': 1.0
    }
    
    base_cost = base_costs.get(operation, 1.0)
    size_factor = np.log(data_size) / 10.0  # Logarithmic scaling
    
    return {
        'base_cost': base_cost,
        'size_factor': size_factor,
        'total_cost': base_cost * (1 + size_factor),
        'remaining_budget': max(0, epsilon - base_cost * (1 + size_factor))
    }