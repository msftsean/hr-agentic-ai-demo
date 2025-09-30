"""
Administrative endpoints for system management.
"""

from fastapi import APIRouter
from typing import Dict, Any
import structlog

logger = structlog.get_logger(__name__)
router = APIRouter()


@router.get("/agents")
async def list_agents() -> Dict[str, Any]:
    """List all registered agents."""
    return {
        "agents": [
            {
                "type": "data_retrieval",
                "status": "active",
                "description": "Handles geospatial data retrieval and processing"
            },
            {
                "type": "evaluation", 
                "status": "active",
                "description": "Provides quality assessment and monitoring"
            },
            {
                "type": "orchestration",
                "status": "active", 
                "description": "Manages workflow coordination"
            }
        ]
    }


@router.get("/metrics")
async def get_system_metrics() -> Dict[str, Any]:
    """Get system metrics."""
    return {
        "uptime": "running",
        "version": "0.1.0",
        "message": "Metrics endpoint - implementation pending"
    }