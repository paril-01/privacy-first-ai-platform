#!/usr/bin/env python3
"""
Mobile-Optimized Luminal Runtime
Optimized for mobile constraints: battery, memory, and performance
"""

import asyncio
import time
import psutil
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
from enum import Enum
from ..core.logging_config import get_logger
from .ffi_bindings import get_ffi_instance

logger = get_logger(__name__)

class DeviceType(Enum):
    """Device types for optimization"""
    MOBILE_LOW = "mobile_low"
    MOBILE_MID = "mobile_mid" 
    MOBILE_HIGH = "mobile_high"
    DESKTOP = "desktop"
    SERVER = "server"

@dataclass
class DeviceProfile:
    """Device performance profile"""
    device_type: DeviceType
    max_memory_mb: int
    max_cpu_threads: int
    battery_optimized: bool
    supports_gpu: bool
    inference_timeout_ms: int
    model_cache_size: int

class ModelOptimization(Enum):
    """Model optimization levels"""
    SPEED = "speed"
    MEMORY = "memory"
    BATTERY = "battery"
    BALANCED = "balanced"

class MobileRuntimeManager:
    """Mobile-optimized Luminal runtime manager"""
    
    def __init__(self):
        self.ffi = get_ffi_instance()
        self.device_profile = self._detect_device_profile()
        self.model_cache = {}
        self.initialized = False
        
        logger.info(f"Mobile runtime initialized for {self.device_profile.device_type.value}")
    
    def _detect_device_profile(self) -> DeviceProfile:
        """Detect device capabilities and create profile"""
        try:
            # Get system info
            memory_gb = psutil.virtual_memory().total / (1024**3)
            cpu_count = psutil.cpu_count()
            
            # Detect device type based on resources
            if memory_gb < 4:
                device_type = DeviceType.MOBILE_LOW
                max_memory_mb = 512
                max_threads = min(2, cpu_count)
                battery_optimized = True
                inference_timeout = 5000
                cache_size = 2
            elif memory_gb < 8:
                device_type = DeviceType.MOBILE_MID
                max_memory_mb = 1024
                max_threads = min(4, cpu_count)
                battery_optimized = True
                inference_timeout = 3000
                cache_size = 4
            else:
                device_type = DeviceType.DESKTOP
                max_memory_mb = 4096
                max_threads = cpu_count
                battery_optimized = False
                inference_timeout = 1000
                cache_size = 16
            
            return DeviceProfile(
                device_type=device_type,
                max_memory_mb=max_memory_mb,
                max_cpu_threads=max_threads,
                battery_optimized=battery_optimized,
                supports_gpu=False,
                inference_timeout_ms=inference_timeout,
                model_cache_size=cache_size
            )
            
        except Exception as e:
            logger.error(f"Device detection failed: {e}")
            # Fallback to conservative profile
            return DeviceProfile(
                device_type=DeviceType.MOBILE_LOW,
                max_memory_mb=512,
                max_cpu_threads=2,
                battery_optimized=True,
                supports_gpu=False,
                inference_timeout_ms=5000,
                model_cache_size=2
            )
    
    async def initialize(self) -> bool:
        """Initialize mobile runtime"""
        try:
            device_config = "cpu"
            if self.device_profile.supports_gpu:
                device_config = "gpu"
            
            success = self.ffi.initialize(device_config)
            if success:
                self.initialized = True
                logger.info("Mobile runtime initialized successfully")
            
            return success
            
        except Exception as e:
            logger.error(f"Mobile runtime initialization failed: {e}")
            return False
    
    async def load_model_optimized(self, model_path: str, config: Dict[str, Any] = None) -> Optional[int]:
        """Load model with mobile optimizations"""
        if not self.initialized:
            await self.initialize()
        
        try:
            # Check cache first
            cache_key = f"{model_path}_{config}"
            if cache_key in self.model_cache:
                logger.info(f"Model loaded from cache: {cache_key}")
                return self.model_cache[cache_key]
            
            # Load model with FFI
            model_id = self.ffi.load_model(model_path, config or {})
            
            if model_id > 0:
                # Cache model if space available
                if len(self.model_cache) < self.device_profile.model_cache_size:
                    self.model_cache[cache_key] = model_id
                    logger.info(f"Model cached: {cache_key}")
            
            return model_id
            
        except Exception as e:
            logger.error(f"Optimized model loading failed: {e}")
            return None
    
    async def run_inference_optimized(self, model_id: int, input_data: List[List[float]], config: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
        """Run optimized inference"""
        try:
            start_time = time.time()
            
            # Run inference
            result = self.ffi.run_inference(model_id, input_data)
            
            if result:
                # Add performance metrics
                inference_time = (time.time() - start_time) * 1000
                result["inference_time_ms"] = inference_time
                result["device_type"] = self.device_profile.device_type.value
                
                logger.info(f"Inference completed in {inference_time:.2f}ms")
            
            return result
            
        except Exception as e:
            logger.error(f"Optimized inference failed: {e}")
            return None
    
    def get_performance_stats(self) -> Dict[str, Any]:
        """Get performance statistics"""
        return {
            "device_profile": {
                "type": self.device_profile.device_type.value,
                "memory_mb": self.device_profile.max_memory_mb,
                "threads": self.device_profile.max_cpu_threads,
                "battery_optimized": self.device_profile.battery_optimized
            },
            "cache": {
                "size": len(self.model_cache),
                "max_size": self.device_profile.model_cache_size,
                "models": list(self.model_cache.keys())
            }
        }
    
    async def cleanup(self):
        """Cleanup mobile runtime"""
        try:
            self.model_cache.clear()
            self.ffi.cleanup()
            self.initialized = False
            logger.info("Mobile runtime cleaned up")
            
        except Exception as e:
            logger.error(f"Mobile runtime cleanup failed: {e}")

# Global mobile runtime instance
_mobile_runtime = None

def get_mobile_runtime() -> MobileRuntimeManager:
    """Get global mobile runtime instance"""
    global _mobile_runtime
    if _mobile_runtime is None:
        _mobile_runtime = MobileRuntimeManager()
    return _mobile_runtime