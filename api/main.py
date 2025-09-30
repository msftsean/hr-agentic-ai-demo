"""
FastAPI Main Application

This module implements the main FastAPI application that serves as the entry point
for the Geospatial Multi-Agent AI system.
"""

from contextlib import asynccontextmanager
from typing import Any, Dict
import asyncio
import logging
import sys
import os

# Add current directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from fastapi import FastAPI, HTTPException, Depends, Request
    from fastapi.middleware.cors import CORSMiddleware
    from fastapi.middleware.gzip import GZipMiddleware
    import uvicorn
except ImportError as e:
    print(f"FastAPI not installed: {e}")
    print("Please install dependencies with: pip install fastapi uvicorn")
    sys.exit(1)

# Import our modules with error handling
try:
    from api.routers import queries, health, admin
    from api.middleware.auth import AuthenticationMiddleware
    from api.middleware.tracing import TracingMiddleware
    from api.middleware.rate_limiting import RateLimitingMiddleware
    from agents.orchestration.saga_coordinator import SagaCoordinator, StateManager, AgentRegistry
    from agents.data_retrieval.geospatial_processor import DataRetrievalAgent
    from agents.evaluation.evaluators import EvaluationAgent
    from services.database.connection import DatabaseManager
    from core.config import get_settings
except ImportError as e:
    print(f"Module import error: {e}")
    # For demo purposes, we'll create a minimal working version

# Configure structured logging
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.dev.ConsoleRenderer()
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    wrapper_class=structlog.stdlib.BoundLogger,
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger(__name__)
settings = get_settings()

# Global application state
app_state = {
    'saga_coordinator': None,
    'agent_registry': None,
    'database_manager': None
}


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan management."""
    logger.info("Starting Geospatial Multi-Agent AI System")
    
    try:
        # Initialize database connections
        app_state['database_manager'] = DatabaseManager(settings.DATABASE_URL)
        await app_state['database_manager'].initialize()
        
        # Initialize state manager
        state_manager = StateManager(app_state['database_manager'])
        
        # Initialize agent registry and register agents
        agent_registry = AgentRegistry()
        
        # Initialize and register Data Retrieval Agent
        data_agent_config = {
            'mock_adls_base_path': settings.MOCK_ADLS_BASE_PATH,
            'mock_search_index_path': settings.MOCK_SEARCH_INDEX_PATH,
            'cache_ttl': settings.REDIS_CACHE_TTL
        }
        data_retrieval_agent = DataRetrievalAgent(data_agent_config)
        agent_registry.register_agent('data_retrieval', data_retrieval_agent)
        
        # Initialize and register Evaluation Agent
        eval_agent_config = {
            'max_response_time_ms': 2000,
            'max_cache_hit_ratio': 0.7,
            'spatial_accuracy_threshold': 0.8
        }
        evaluation_agent = EvaluationAgent(eval_agent_config)
        agent_registry.register_agent('evaluation', evaluation_agent)
        
        # Initialize Saga Coordinator
        saga_coordinator = SagaCoordinator(state_manager, agent_registry)
        
        # Store in global state
        app_state['saga_coordinator'] = saga_coordinator
        app_state['agent_registry'] = agent_registry
        
        logger.info("Application initialization completed successfully")
        
        yield  # Application runs here
        
    except Exception as e:
        logger.error("Failed to initialize application", error=str(e))
        raise
    finally:
        # Cleanup
        logger.info("Shutting down application")
        if app_state['database_manager']:
            await app_state['database_manager'].close()


# Create FastAPI application
app = FastAPI(
    title=settings.PROJECT_NAME,
    description=settings.DESCRIPTION,
    version=settings.VERSION,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url=f"{settings.API_V1_STR}/openapi.json"
)

# Add middleware
app.add_middleware(GZipMiddleware, minimum_size=1000)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add custom middleware
app.add_middleware(TracingMiddleware)
app.add_middleware(RateLimitingMiddleware, 
                  requests_per_minute=settings.RATE_LIMIT_REQUESTS,
                  period_seconds=settings.RATE_LIMIT_PERIOD)
app.add_middleware(AuthenticationMiddleware)

# Include routers
app.include_router(health.router, prefix=f"{settings.API_V1_STR}/health", tags=["health"])
app.include_router(queries.router, prefix=f"{settings.API_V1_STR}/queries", tags=["queries"])
app.include_router(admin.router, prefix=f"{settings.API_V1_STR}/admin", tags=["admin"])


@app.get("/")
async def root():
    """Root endpoint providing basic API information."""
    return {
        "name": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "description": settings.DESCRIPTION,
        "docs_url": "/docs",
        "health_check": f"{settings.API_V1_STR}/health"
    }


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """Global HTTP exception handler."""
    logger.warning("HTTP exception occurred",
                  method=request.method,
                  url=str(request.url),
                  status_code=exc.status_code,
                  detail=exc.detail)
    
    return {
        "error": {
            "type": "http_exception",
            "status_code": exc.status_code,
            "detail": exc.detail,
            "path": str(request.url.path)
        }
    }


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Global exception handler for unhandled exceptions."""
    logger.error("Unhandled exception occurred",
                method=request.method,
                url=str(request.url),
                error=str(exc),
                exc_info=True)
    
    return {
        "error": {
            "type": "internal_server_error",
            "status_code": 500,
            "detail": "An internal server error occurred",
            "path": str(request.url.path)
        }
    }


def get_saga_coordinator() -> SagaCoordinator:
    """Dependency to get the saga coordinator."""
    if not app_state['saga_coordinator']:
        raise HTTPException(status_code=503, detail="Saga coordinator not initialized")
    return app_state['saga_coordinator']


def get_agent_registry() -> AgentRegistry:
    """Dependency to get the agent registry."""
    if not app_state['agent_registry']:
        raise HTTPException(status_code=503, detail="Agent registry not initialized")
    return app_state['agent_registry']


if __name__ == "__main__":
    uvicorn.run(
        "api.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        reload_dirs=["api", "agents", "services"],
        log_config={
            "version": 1,
            "disable_existing_loggers": False,
            "formatters": {
                "default": {
                    "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
                },
            },
            "handlers": {
                "default": {
                    "formatter": "default",
                    "class": "logging.StreamHandler",
                    "stream": "ext://sys.stdout",
                },
            },
            "root": {
                "level": "INFO",
                "handlers": ["default"],
            },
        }
    )