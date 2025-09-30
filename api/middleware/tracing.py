"""
Distributed tracing middleware.
"""

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
import uuid


class TracingMiddleware(BaseHTTPMiddleware):
    """Simple tracing middleware."""
    
    async def dispatch(self, request: Request, call_next):
        # Add correlation ID for tracing
        correlation_id = str(uuid.uuid4())
        request.state.correlation_id = correlation_id
        
        response = await call_next(request)
        
        response.headers["X-Correlation-ID"] = correlation_id
        
        return response