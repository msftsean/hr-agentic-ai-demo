"""
Health check endpoints for system monitoring.
"""

from fastapi import APIRouter, Depends
from typing import Dict, Any
import structlog

from api.main import get_agent_registry

logger = structlog.get_logger(__name__)
router = APIRouter()


@router.get("/")
async def health_check() -> Dict[str, Any]:
    """Basic health check endpoint."""
    return {
        "status": "healthy",
        "service": "geospatial-multi-agent-ai",
        "version": "0.1.0"
    }


@router.get("/detailed")
async def detailed_health_check(
    agent_registry = Depends(get_agent_registry)
) -> Dict[str, Any]:
    """Detailed health check including all agents."""
    health_status = {
        "status": "healthy",
        "service": "geospatial-multi-agent-ai",
        "version": "0.1.0",
        "agents": {}
    }
    
    try:
        # Check all registered agents
        for agent_type in agent_registry.list_agents():
            agent = await agent_registry.get_agent(agent_type)
            agent_health = await agent.execute_action("health_check", {})
            health_status["agents"][agent_type] = agent_health
            
    except Exception as e:
        logger.error("Health check failed", error=str(e))
        health_status["status"] = "degraded"
        health_status["error"] = str(e)
    
    return health_status