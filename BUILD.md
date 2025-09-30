# Build Guide: Geospatial Multi-Agent AI System

## Overview

This guide provides detailed instructions for building, customizing, and extending the Geospatial Multi-Agent AI System from source code.

## Table of Contents

- [Development Environment Setup](#development-environment-setup)
- [Project Structure](#project-structure)
- [Building from Source](#building-from-source)
- [Customization Guide](#customization-guide)
- [Testing Strategy](#testing-strategy)
- [CI/CD Pipeline](#cicd-pipeline)
- [Extension Points](#extension-points)

## Development Environment Setup

### Prerequisites

- **Python 3.11+** with pip
- **Git** for version control
- **Docker** (optional, for full stack)
- **IDE**: VS Code, PyCharm, or similar
- **Poetry** (recommended for dependency management)

### Initial Setup

```bash
# Clone repository
git clone <repository-url>
cd geospatial-multi-agent-ai

# Setup Poetry (recommended)
curl -sSL https://install.python-poetry.org | python3 -
poetry install
poetry shell

# OR setup with pip
python -m venv .venv
source .venv/Scripts/activate  # Windows
pip install -r requirements.txt
```

### IDE Configuration

#### VS Code Setup

Install recommended extensions:
```bash
code --install-extension ms-python.python
code --install-extension ms-python.black-formatter
code --install-extension ms-python.isort
code --install-extension ms-python.pylint
```

`.vscode/settings.json`:
```json
{
    "python.defaultInterpreterPath": "./.venv/Scripts/python.exe",
    "python.formatting.provider": "black",
    "python.linting.enabled": true,
    "python.linting.pylintEnabled": true,
    "python.testing.pytestEnabled": true,
    "python.testing.pytestArgs": ["tests/"]
}
```

## Project Structure

```
geospatial-multi-agent-ai/
├── agents/                          # Core agent implementations
│   ├── orchestration/              # Saga pattern orchestrator
│   │   ├── saga_coordinator.py     # Main orchestration logic
│   │   ├── workflow_engine.py      # Workflow execution
│   │   └── state_manager.py        # State persistence
│   ├── data_retrieval/            # Data processing agent
│   │   ├── geospatial_processor.py # GeoJSON handling
│   │   ├── azure_connectors.py     # Mock Azure services
│   │   └── data_validator.py       # Quality validation
│   └── evaluation/                # Quality assessment agent
│       ├── accuracy_evaluator.py   # Accuracy metrics
│       ├── latency_evaluator.py    # Performance metrics
│       └── consistency_evaluator.py # Consistency checks
├── api/                           # FastAPI application
│   ├── main.py                    # Application entry point
│   ├── routers/                   # API route handlers
│   │   ├── queries.py             # Query processing
│   │   ├── health.py              # Health checks
│   │   └── admin.py               # Administrative endpoints
│   └── middleware/                # Custom middleware
│       ├── auth.py                # Authentication
│       ├── tracing.py             # Distributed tracing
│       └── rate_limiting.py       # Rate limiting
├── services/                      # Shared services
│   ├── azure_simulation/          # Mock Azure services
│   ├── database/                  # Database utilities
│   └── security/                  # Security utilities
├── core/                          # Core configuration
│   └── config.py                  # Settings management
├── data/                          # Sample data
│   ├── geojson/                   # GeoJSON samples
│   ├── metadata/                  # Metadata samples
│   └── schemas/                   # Validation schemas
├── tests/                         # Test suite
│   ├── unit/                      # Unit tests
│   ├── integration/               # Integration tests
│   └── e2e/                       # End-to-end tests
├── deployment/                    # Deployment configs
│   ├── docker/                    # Docker files
│   └── kubernetes/                # K8s manifests
├── monitoring/                    # Observability
│   ├── prometheus/                # Metrics config
│   └── grafana/                   # Dashboard config
├── scripts/                       # Utility scripts
├── docs/                          # Documentation
├── demo_app.py                    # Simplified demo app
├── docker-compose.yml             # Local development
├── pyproject.toml                 # Python project config
├── requirements.txt               # Python dependencies
├── .env.example                   # Environment template
├── README.md                      # Project overview
├── DEPLOYMENT.md                  # Deployment guide
├── DEMO.md                        # Demo guide
└── BUILD.md                       # This build guide
```

## Building from Source

### Step 1: Environment Configuration

```bash
# Copy environment template
cp .env.example .env

# Edit configuration
nano .env
```

Key configuration sections:
```bash
# Application
DEBUG=true
ENVIRONMENT=development
SECRET_KEY=dev-secret-key

# Database (optional for basic demo)
DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/geodb

# Cache
REDIS_URL=redis://localhost:6379/0

# Data paths
MOCK_ADLS_BASE_PATH=./data/mock_adls
GEOJSON_DATA_PATH=./data/geojson
```

### Step 2: Install Dependencies

Using Poetry (recommended):
```bash
poetry install
poetry install --extras "dev,test"
```

Using pip:
```bash
pip install -r requirements.txt
pip install -r requirements-dev.txt  # Development dependencies
```

### Step 3: Build Application

```bash
# Install in development mode
pip install -e .

# OR build distribution package
poetry build
# Creates dist/geospatial_multi_agent_ai-*.whl
```

### Step 4: Run Tests

```bash
# Run all tests
poetry run pytest

# Run with coverage
poetry run pytest --cov=agents --cov=api --cov=services

# Run specific test categories
poetry run pytest tests/unit/
poetry run pytest tests/integration/
poetry run pytest tests/e2e/
```

### Step 5: Code Quality Checks

```bash
# Format code
poetry run black .
poetry run isort .

# Type checking
poetry run mypy agents/ api/ services/

# Linting
poetry run pylint agents/ api/ services/

# Security scan
poetry run bandit -r agents/ api/ services/
```

### Step 6: Build Docker Images

```bash
# Build development image
docker build -f deployment/docker/Dockerfile.api -t geospatial-ai:dev .

# Build production image
docker build -f deployment/docker/Dockerfile.api --target production -t geospatial-ai:prod .

# Build with specific Python version
docker build --build-arg PYTHON_VERSION=3.11 -t geospatial-ai:py311 .
```

## Customization Guide

### Adding New Agents

1. **Create Agent Directory**:
```bash
mkdir agents/my_new_agent
touch agents/my_new_agent/__init__.py
```

2. **Implement Agent Class**:
```python
# agents/my_new_agent/processor.py
from typing import Dict, Any
import structlog

logger = structlog.get_logger(__name__)

class MyNewAgent:
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = logger.bind(component="my_new_agent")
    
    async def execute_action(self, action: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Execute agent action."""
        if action == "my_action":
            return await self._my_action(parameters)
        raise ValueError(f"Unknown action: {action}")
    
    async def _my_action(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Implement your custom logic here."""
        self.logger.info("Executing custom action", params=params)
        return {"result": "success", "data": params}
```

3. **Register Agent**:
```python
# In api/main.py or appropriate initialization code
from agents.my_new_agent.processor import MyNewAgent

# Initialize and register
my_agent = MyNewAgent(config)
agent_registry.register_agent('my_new_agent', my_agent)
```

### Adding New API Endpoints

1. **Create Router**:
```python
# api/routers/my_endpoints.py
from fastapi import APIRouter, Depends
from typing import Dict, Any

router = APIRouter()

@router.get("/my-endpoint")
async def my_endpoint() -> Dict[str, Any]:
    return {"message": "Hello from my endpoint"}

@router.post("/my-data")
async def process_my_data(data: Dict[str, Any]) -> Dict[str, Any]:
    # Process data
    return {"processed": data}
```

2. **Include Router**:
```python
# In api/main.py
from api.routers import my_endpoints

app.include_router(
    my_endpoints.router, 
    prefix=f"{settings.API_V1_STR}/my", 
    tags=["my-endpoints"]
)
```

### Custom Data Sources

1. **Implement Data Connector**:
```python
# services/data_sources/my_source.py
class MyDataSource:
    async def fetch_data(self, query: str) -> Dict[str, Any]:
        # Implement data fetching logic
        return {"data": "from my source"}
```

2. **Integrate with Data Retrieval Agent**:
```python
# In agents/data_retrieval/geospatial_processor.py
from services.data_sources.my_source import MyDataSource

class DataRetrievalAgent:
    def __init__(self, config):
        # ... existing code ...
        self.my_source = MyDataSource(config)
    
    async def _retrieve_from_my_source(self, query):
        return await self.my_source.fetch_data(query)
```

### Custom Evaluators

1. **Create Evaluator**:
```python
# agents/evaluation/my_evaluator.py
class MyCustomEvaluator:
    async def evaluate_custom_metric(self, data: Dict[str, Any]) -> float:
        # Implement custom evaluation logic
        return 0.95  # Score between 0 and 1
```

2. **Integrate with Evaluation Agent**:
```python
# In agents/evaluation/evaluators.py
from .my_evaluator import MyCustomEvaluator

class EvaluationAgent:
    def __init__(self, config):
        # ... existing code ...
        self.my_evaluator = MyCustomEvaluator(config)
```

## Testing Strategy

### Unit Tests

```python
# tests/unit/test_data_retrieval.py
import pytest
from agents.data_retrieval.geospatial_processor import DataRetrievalAgent

@pytest.mark.asyncio
async def test_health_check():
    """Test agent health check."""
    agent = DataRetrievalAgent({})
    result = await agent.execute_action("health_check", {})
    assert result["agent"] == "data_retrieval"
    assert result["status"] == "healthy"

@pytest.fixture
def sample_geojson():
    """Sample GeoJSON data for testing."""
    return {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {"name": "Test Feature"},
                "geometry": {"type": "Point", "coordinates": [-122.0, 47.0]}
            }
        ]
    }
```

### Integration Tests

```python
# tests/integration/test_api_endpoints.py
import pytest
from fastapi.testclient import TestClient
from api.main import app

client = TestClient(app)

def test_health_endpoint():
    """Test health check endpoint."""
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"

def test_geospatial_query():
    """Test geospatial query endpoint."""
    query = {
        "query_text": "Test query",
        "data_sources": ["geojson"],
        "max_results": 10
    }
    response = client.post("/api/v1/queries/geospatial", json=query)
    assert response.status_code == 200
    assert "workflow_id" in response.json()
```

### End-to-End Tests

```python
# tests/e2e/test_full_workflow.py
import pytest
import asyncio
from agents.orchestration.saga_coordinator import SagaCoordinator

@pytest.mark.asyncio
async def test_complete_workflow():
    """Test complete multi-agent workflow."""
    # Setup
    coordinator = SagaCoordinator(state_manager, agent_registry)
    
    # Execute workflow
    result = await coordinator.execute_workflow(workflow_definition)
    
    # Verify
    assert result.status == "completed"
    assert len(result.step_results) > 0
```

### Performance Tests

```python
# tests/performance/test_load.py
import pytest
import asyncio
import time

@pytest.mark.performance
async def test_query_performance():
    """Test query response time under load."""
    start_time = time.time()
    
    # Execute multiple concurrent queries
    tasks = [process_query() for _ in range(100)]
    results = await asyncio.gather(*tasks)
    
    end_time = time.time()
    avg_time = (end_time - start_time) / len(results)
    
    assert avg_time < 0.5  # Average under 500ms
    assert all(r["status"] == "success" for r in results)
```

## CI/CD Pipeline

### GitHub Actions Workflow

```yaml
# .github/workflows/ci.yml
name: CI/CD Pipeline

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        python-version: [3.11, 3.12]
    
    steps:
    - uses: actions/checkout@v3
    
    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: ${{ matrix.python-version }}
    
    - name: Install Poetry
      uses: snok/install-poetry@v1
    
    - name: Install dependencies
      run: poetry install
    
    - name: Run tests
      run: poetry run pytest --cov=agents --cov=api --cov=services
    
    - name: Run linting
      run: |
        poetry run black --check .
        poetry run isort --check-only .
        poetry run pylint agents/ api/ services/
    
    - name: Type checking
      run: poetry run mypy agents/ api/ services/
    
    - name: Security scan
      run: poetry run bandit -r agents/ api/ services/

  build:
    needs: test
    runs-on: ubuntu-latest
    if: github.ref == 'refs/heads/main'
    
    steps:
    - uses: actions/checkout@v3
    
    - name: Build Docker image
      run: docker build -t geospatial-ai:${{ github.sha }} .
    
    - name: Run security scan
      run: docker run --rm -v /var/run/docker.sock:/var/run/docker.sock anchore/grype geospatial-ai:${{ github.sha }}
    
    - name: Push to registry
      run: |
        echo ${{ secrets.DOCKER_PASSWORD }} | docker login -u ${{ secrets.DOCKER_USERNAME }} --password-stdin
        docker push geospatial-ai:${{ github.sha }}
```

### Pre-commit Hooks

```yaml
# .pre-commit-config.yaml
repos:
-   repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v4.4.0
    hooks:
    -   id: trailing-whitespace
    -   id: end-of-file-fixer
    -   id: check-yaml
    -   id: check-added-large-files

-   repo: https://github.com/psf/black
    rev: 23.3.0
    hooks:
    -   id: black

-   repo: https://github.com/pycqa/isort
    rev: 5.12.0
    hooks:
    -   id: isort

-   repo: https://github.com/pycqa/pylint
    rev: v3.0.0a6
    hooks:
    -   id: pylint
```

Install pre-commit:
```bash
poetry run pre-commit install
```

## Extension Points

### Plugin Architecture

Create a plugin system for extending functionality:

```python
# core/plugins.py
from abc import ABC, abstractmethod
from typing import Dict, Any

class AgentPlugin(ABC):
    @abstractmethod
    async def process(self, data: Dict[str, Any]) -> Dict[str, Any]:
        pass

class PluginManager:
    def __init__(self):
        self.plugins = {}
    
    def register_plugin(self, name: str, plugin: AgentPlugin):
        self.plugins[name] = plugin
    
    async def execute_plugin(self, name: str, data: Dict[str, Any]) -> Dict[str, Any]:
        if name in self.plugins:
            return await self.plugins[name].process(data)
        raise ValueError(f"Plugin {name} not found")
```

### Configuration Management

Extend configuration system:

```python
# core/config.py
from pydantic import BaseSettings
from typing import Dict, Any

class ExtendedSettings(BaseSettings):
    # Add your custom settings
    CUSTOM_FEATURE_ENABLED: bool = False
    CUSTOM_API_KEY: str = ""
    PLUGIN_CONFIG: Dict[str, Any] = {}
    
    class Config:
        env_file = ".env"
        case_sensitive = True
```

### Monitoring Extensions

Add custom metrics:

```python
# monitoring/custom_metrics.py
from prometheus_client import Counter, Histogram, Gauge

# Custom metrics
CUSTOM_REQUESTS = Counter('custom_requests_total', 'Total custom requests')
CUSTOM_DURATION = Histogram('custom_duration_seconds', 'Custom operation duration')
CUSTOM_ACTIVE_USERS = Gauge('custom_active_users', 'Number of active users')

def track_custom_metric():
    CUSTOM_REQUESTS.inc()
    with CUSTOM_DURATION.time():
        # Your custom operation
        pass
```

## Build Optimization

### Performance Optimization

```python
# Use connection pooling
import asyncpg

async def create_db_pool():
    return await asyncpg.create_pool(
        dsn=DATABASE_URL,
        min_size=10,
        max_size=20,
        command_timeout=60
    )

# Cache frequently used data
from functools import lru_cache

@lru_cache(maxsize=1000)
def expensive_computation(input_data: str) -> str:
    # Expensive operation
    return result
```

### Memory Optimization

```python
# Use generators for large datasets
def process_large_dataset():
    for chunk in read_data_in_chunks():
        yield process_chunk(chunk)

# Implement proper cleanup
import weakref

class ResourceManager:
    def __init__(self):
        self._resources = weakref.WeakValueDictionary()
    
    def cleanup(self):
        # Clean up resources
        pass
```

### Docker Optimization

Multi-stage Dockerfile for smaller images:

```dockerfile
# Build stage
FROM python:3.11-slim as builder
WORKDIR /app
COPY pyproject.toml poetry.lock ./
RUN pip install poetry && poetry export -f requirements.txt --output requirements.txt

# Runtime stage
FROM python:3.11-slim as runtime
WORKDIR /app
COPY --from=builder /app/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 8000
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

## Troubleshooting Build Issues

### Common Issues

1. **Import Errors**:
```bash
# Check PYTHONPATH
export PYTHONPATH="${PYTHONPATH}:$(pwd)"

# Install in development mode
pip install -e .
```

2. **Dependency Conflicts**:
```bash
# Clear pip cache
pip cache purge

# Reinstall from scratch
rm -rf .venv
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

3. **Docker Build Failures**:
```bash
# Clear Docker cache
docker system prune -a

# Build without cache
docker build --no-cache -t geospatial-ai .
```

### Debug Mode

Enable debug logging:

```python
# In .env
DEBUG=true
LOG_LEVEL=DEBUG

# In code
import logging
logging.basicConfig(level=logging.DEBUG)
```

## Contributing

### Development Workflow

1. **Fork and Clone**:
```bash
git clone https://github.com/your-username/geospatial-multi-agent-ai.git
cd geospatial-multi-agent-ai
```

2. **Create Feature Branch**:
```bash
git checkout -b feature/my-new-feature
```

3. **Make Changes**:
   - Write code
   - Add tests
   - Update documentation

4. **Run Quality Checks**:
```bash
poetry run pytest
poetry run black .
poetry run pylint agents/ api/ services/
```

5. **Submit Pull Request**:
   - Create PR with clear description
   - Include tests and documentation
   - Ensure CI passes

### Code Standards

- **Style**: Follow PEP 8, use Black formatter
- **Documentation**: Use Google-style docstrings
- **Testing**: Maintain >90% test coverage
- **Type Hints**: Use type hints throughout
- **Logging**: Use structured logging with context

This build guide provides everything needed to build, customize, and extend the Geospatial Multi-Agent AI System. The modular architecture makes it easy to add new features while maintaining code quality and performance.