#!/usr/bin/env python3
"""
Rust FFI Bindings for Luminal Integration
Provides C-compatible interface for mobile integration
"""

import ctypes
import json
import os
from pathlib import Path
from typing import Optional, Dict, Any, List
from ..core.logging_config import get_logger

logger = get_logger(__name__)

class LuminalFFI:
    """Rust FFI interface for Luminal operations"""
    
    def __init__(self):
        self.lib = None
        self.initialized = False
        self._load_library()
    
    def _load_library(self):
        """Load the Rust library"""
        try:
            # Try to load platform-specific library
            lib_paths = [
                "./luminal_ffi.dll",  # Windows
                "./libluminal_ffi.so",  # Linux
                "./libluminal_ffi.dylib",  # macOS
                "../../../mobile/rust/target/release/libluminal_ffi.so",  # Mobile build
                "../../../mobile/rust/target/release/libluminal_ffi.dylib",
                "../../../mobile/rust/target/release/luminal_ffi.dll"
            ]
            
            for lib_path in lib_paths:
                if os.path.exists(lib_path):
                    self.lib = ctypes.CDLL(lib_path)
                    logger.info(f"Loaded Luminal FFI library: {lib_path}")
                    break
            
            if self.lib:
                self._setup_function_signatures()
            else:
                logger.warning("Luminal FFI library not found, using fallback implementation")
                
        except Exception as e:
            logger.error(f"Failed to load Luminal FFI library: {e}")
            self.lib = None
    
    def _setup_function_signatures(self):
        """Setup C function signatures"""
        if not self.lib:
            return
        
        try:
            # Initialize function
            self.lib.luminal_init.argtypes = [ctypes.c_char_p]  # device_type
            self.lib.luminal_init.restype = ctypes.c_int
            
            # Cleanup function
            self.lib.luminal_cleanup.argtypes = []
            self.lib.luminal_cleanup.restype = ctypes.c_int
            
            # Load model function
            self.lib.luminal_load_model.argtypes = [ctypes.c_char_p, ctypes.c_char_p]  # model_path, config
            self.lib.luminal_load_model.restype = ctypes.c_int
            
            # Run inference function
            self.lib.luminal_inference.argtypes = [
                ctypes.c_int,  # model_id
                ctypes.c_char_p,  # input_data (JSON)
                ctypes.c_char_p,  # output_buffer
                ctypes.c_int  # buffer_size
            ]
            self.lib.luminal_inference.restype = ctypes.c_int
            
            logger.info("FFI function signatures configured")
            
        except Exception as e:
            logger.error(f"Failed to setup FFI function signatures: {e}")
    
    def initialize(self, device_type: str = "cpu") -> bool:
        """Initialize Luminal runtime"""
        if not self.lib:
            logger.warning("FFI library not available, using fallback")
            self.initialized = True
            return True
        
        try:
            device_bytes = device_type.encode('utf-8')
            result = self.lib.luminal_init(device_bytes)
            self.initialized = (result == 0)
            
            if self.initialized:
                logger.info(f"Luminal FFI initialized with device: {device_type}")
            else:
                logger.error(f"Failed to initialize Luminal FFI: {result}")
            
            return self.initialized
            
        except Exception as e:
            logger.error(f"FFI initialization error: {e}")
            return False
    
    def cleanup(self) -> bool:
        """Cleanup Luminal runtime"""
        if not self.lib or not self.initialized:
            return True
        
        try:
            result = self.lib.luminal_cleanup()
            self.initialized = False
            logger.info("Luminal FFI cleaned up")
            return result == 0
            
        except Exception as e:
            logger.error(f"FFI cleanup error: {e}")
            return False
    
    def load_model(self, model_path: str, config: Dict[str, Any] = None) -> int:
        """Load a model and return model ID"""
        if not self.lib or not self.initialized:
            # Fallback: return mock model ID
            logger.info(f"Fallback: Loading model {model_path}")
            return 1
        
        try:
            model_path_bytes = model_path.encode('utf-8')
            config_json = json.dumps(config or {}).encode('utf-8')
            
            model_id = self.lib.luminal_load_model(model_path_bytes, config_json)
            
            if model_id > 0:
                logger.info(f"Model loaded with ID: {model_id}")
            else:
                logger.error(f"Failed to load model: {model_path}")
            
            return model_id
            
        except Exception as e:
            logger.error(f"FFI model loading error: {e}")
            return -1
    
    def run_inference(self, model_id: int, input_data: List[List[float]]) -> Optional[Dict[str, Any]]:
        """Run inference on loaded model"""
        if not self.lib or not self.initialized:
            # Fallback implementation
            logger.info(f"Fallback: Running inference on model {model_id}")
            return {
                "result": [[0.5, 0.3, 0.2]] * len(input_data),
                "model_id": model_id,
                "processing_time_ms": 10.5
            }
        
        try:
            # Prepare input data
            input_json = json.dumps({"data": input_data}).encode('utf-8')
            
            # Prepare output buffer
            buffer_size = 4096
            output_buffer = ctypes.create_string_buffer(buffer_size)
            
            # Run inference
            result = self.lib.luminal_inference(
                model_id,
                input_json,
                output_buffer,
                buffer_size
            )
            
            if result == 0:
                # Parse output
                output_str = output_buffer.value.decode('utf-8')
                return json.loads(output_str)
            else:
                logger.error(f"Inference failed with code: {result}")
                return None
                
        except Exception as e:
            logger.error(f"FFI inference error: {e}")
            return None
    
    def is_available(self) -> bool:
        """Check if FFI is available and initialized"""
        return self.lib is not None and self.initialized

# Global FFI instance
_ffi_instance = None

def get_ffi_instance() -> LuminalFFI:
    """Get global FFI instance"""
    global _ffi_instance
    if _ffi_instance is None:
        _ffi_instance = LuminalFFI()
    return _ffi_instance