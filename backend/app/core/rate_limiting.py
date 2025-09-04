"""
Rate limiting middleware for API protection
"""

import time
import logging
from typing import Dict, Optional
from fastapi import Request, HTTPException, status
from collections import defaultdict, deque

logger = logging.getLogger(__name__)

class InMemoryRateLimiter:
    """Simple in-memory rate limiter"""
    
    def __init__(self, requests_per_minute: int = 100):
        self.requests_per_minute = requests_per_minute
        self.requests: Dict[str, deque] = defaultdict(deque)
        self.window_size = 60  # 60 seconds
    
    def is_allowed(self, identifier: str) -> bool:
        """Check if request is allowed"""
        now = time.time()
        
        # Clean old requests
        while self.requests[identifier] and self.requests[identifier][0] < now - self.window_size:
            self.requests[identifier].popleft()
        
        # Check if under limit
        if len(self.requests[identifier]) >= self.requests_per_minute:
            return False
        
        # Add current request
        self.requests[identifier].append(now)
        return True
    
    def get_remaining(self, identifier: str) -> int:
        """Get remaining requests for identifier"""
        now = time.time()
        
        # Clean old requests
        while self.requests[identifier] and self.requests[identifier][0] < now - self.window_size:
            self.requests[identifier].popleft()
        
        return max(0, self.requests_per_minute - len(self.requests[identifier]))

# Global rate limiter instance
rate_limiter = InMemoryRateLimiter()

async def rate_limit_middleware(request: Request, call_next):
    """Rate limiting middleware"""
    
    # Skip rate limiting for health checks
    if request.url.path.startswith("/api/v1/health"):
        return await call_next(request)
    
    # Get client identifier (IP address)
    client_ip = request.client.host if request.client else "unknown"
    
    # Check rate limit
    if not rate_limiter.is_allowed(client_ip):
        logger.warning(f"Rate limit exceeded for {client_ip}")
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded. Please try again later.",
            headers={"Retry-After": "60"}
        )
    
    # Add rate limit headers
    response = await call_next(request)
    remaining = rate_limiter.get_remaining(client_ip)
    
    response.headers["X-RateLimit-Limit"] = str(rate_limiter.requests_per_minute)
    response.headers["X-RateLimit-Remaining"] = str(remaining)
    response.headers["X-RateLimit-Reset"] = str(int(time.time() + 60))
    
    return response