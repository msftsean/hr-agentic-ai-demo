"""
Configuration settings for the Geospatial Multi-Agent AI System.
"""

from functools import lru_cache
from typing import List, Optional
import os

from pydantic import BaseSettings, Field


class Settings(BaseSettings):
    """Application settings."""
    
    # Environment
    DEBUG: bool = Field(default=False, env="DEBUG")
    ENVIRONMENT: str = Field(default="development", env="ENVIRONMENT")
    
    # Database
    DATABASE_URL: str = Field(env="DATABASE_URL")
    DATABASE_TEST_URL: Optional[str] = Field(default=None, env="DATABASE_TEST_URL")
    
    # Redis
    REDIS_URL: str = Field(default="redis://localhost:6379/0", env="REDIS_URL")
    REDIS_CACHE_TTL: int = Field(default=3600, env="REDIS_CACHE_TTL")
    
    # Security
    SECRET_KEY: str = Field(env="SECRET_KEY")
    ALGORITHM: str = Field(default="HS256", env="ALGORITHM")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=30, env="ACCESS_TOKEN_EXPIRE_MINUTES")
    REFRESH_TOKEN_EXPIRE_DAYS: int = Field(default=7, env="REFRESH_TOKEN_EXPIRE_DAYS")
    
    # API
    API_V1_STR: str = Field(default="/api/v1", env="API_V1_STR")
    PROJECT_NAME: str = Field(default="Geospatial Multi-Agent AI", env="PROJECT_NAME")
    VERSION: str = Field(default="0.1.0", env="VERSION")
    DESCRIPTION: str = Field(
        default="Multi-agent AI system for geospatial data processing",
        env="DESCRIPTION"
    )
    
    # CORS
    BACKEND_CORS_ORIGINS: List[str] = Field(
        default=["http://localhost:3000", "http://localhost:8000"],
        env="BACKEND_CORS_ORIGINS"
    )
    
    # Rate Limiting
    RATE_LIMIT_REQUESTS: int = Field(default=100, env="RATE_LIMIT_REQUESTS")
    RATE_LIMIT_PERIOD: int = Field(default=60, env="RATE_LIMIT_PERIOD")
    
    # Azure Mock Services
    MOCK_ADLS_BASE_PATH: str = Field(default="./data/mock_adls", env="MOCK_ADLS_BASE_PATH")
    MOCK_SEARCH_INDEX_PATH: str = Field(
        default="./data/mock_search_indexes",
        env="MOCK_SEARCH_INDEX_PATH"
    )
    MOCK_KEYVAULT_SECRETS_PATH: str = Field(
        default="./data/mock_keyvault",
        env="MOCK_KEYVAULT_SECRETS_PATH"
    )
    
    # Tracing
    JAEGER_AGENT_HOST: str = Field(default="localhost", env="JAEGER_AGENT_HOST")
    JAEGER_AGENT_PORT: int = Field(default=6831, env="JAEGER_AGENT_PORT")
    TRACING_ENABLED: bool = Field(default=True, env="TRACING_ENABLED")
    
    # Metrics
    PROMETHEUS_ENABLED: bool = Field(default=True, env="PROMETHEUS_ENABLED")
    PROMETHEUS_PORT: int = Field(default=8001, env="PROMETHEUS_PORT")
    
    # Logging
    LOG_LEVEL: str = Field(default="INFO", env="LOG_LEVEL")
    LOG_FORMAT: str = Field(default="json", env="LOG_FORMAT")
    
    # Agent Configuration
    ORCHESTRATION_AGENT_MAX_RETRIES: int = Field(
        default=3,
        env="ORCHESTRATION_AGENT_MAX_RETRIES"
    )
    DATA_RETRIEVAL_AGENT_TIMEOUT: int = Field(
        default=30,
        env="DATA_RETRIEVAL_AGENT_TIMEOUT"
    )
    EVALUATION_AGENT_BATCH_SIZE: int = Field(
        default=10,
        env="EVALUATION_AGENT_BATCH_SIZE"
    )
    
    # Vector Database
    CHROMA_PERSIST_DIRECTORY: str = Field(
        default="./data/chroma_db",
        env="CHROMA_PERSIST_DIRECTORY"
    )
    EMBEDDING_MODEL: str = Field(
        default="all-MiniLM-L6-v2",
        env="EMBEDDING_MODEL"
    )
    
    # Mock Data
    GEOJSON_DATA_PATH: str = Field(default="./data/geojson", env="GEOJSON_DATA_PATH")
    METADATA_PATH: str = Field(default="./data/metadata", env="METADATA_PATH")
    SCHEMAS_PATH: str = Field(default="./data/schemas", env="SCHEMAS_PATH")
    
    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()