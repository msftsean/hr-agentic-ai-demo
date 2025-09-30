"""
Authentication middleware (simplified for demo).
"""

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
import time


class AuthenticationMiddleware(BaseHTTPMiddleware):
    """Simple authentication middleware."""
    
    async def dispatch(self, request: Request, call_next):
        # For demo purposes, allow all requests
        # In production, implement proper JWT validation
        start_time = time.time()
        
        response = await call_next(request)
        
        process_time = time.time() - start_time
        response.headers["X-Process-Time"] = str(process_time)
        
        return response