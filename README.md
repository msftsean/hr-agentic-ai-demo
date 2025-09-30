# 🌍 Geospatial Multi-Agent AI System

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.104+-green.svg)](https://fastapi.tiangolo.com/)
[![Docker](https://img.shields.io/badge/Docker-Ready-blue.svg)](https://www.docker.com/)

A sophisticated **multi-agent AI application** that demonstrates enterprise-grade patterns for geospatial data processing using deterministic orchestration, comprehensive evaluation frameworks, and secure access patterns. This system serves as both a functional application and a reference implementation for complex AI workflows in regulated environments.

## 🎯 **Built with Spec-Driven Development**

This project was created using [GitHub's Spec-Kit](https://github.com/github/spec-kit) methodology, demonstrating how to build production-ready AI systems through:
- **📋 Constitutional Design**: Clear principles and governance
- **🎯 Specification-First**: Detailed requirements before implementation  
- **🏗️ Technical Planning**: Architecture-driven development
- **✅ Task-Driven Execution**: Structured implementation approach

## ⚡ **Quick Start** (2 minutes)

```bash
# Clone and setup
git clone https://github.com/your-username/geospatial-multi-agent-ai.git
cd geospatial-multi-agent-ai

# Install dependencies
python -m venv .venv
source .venv/Scripts/activate  # Windows Git Bash
pip install fastapi uvicorn pydantic structlog

# Run demo
python demo_app.py
```

**🚀 Ready!** Visit http://localhost:8001/docs for interactive API documentation.

## Architecture

The system implements a three-agent architecture:

- **Orchestration Agent**: Manages workflow coordination using the Saga pattern for deterministic, recoverable operations
- **Data Retrieval Agent**: Handles geospatial data access and processing from simulated Azure services
- **Evaluation Agent**: Provides continuous quality assessment, performance monitoring, and consistency validation

## Key Features

### 🔒 Security & Compliance
- Zero Trust Architecture with no direct data access patterns
- Least privilege access control with role-based permissions
- Comprehensive audit trails and compliance reporting
- Secure secrets management simulation

### 🔄 Deterministic Orchestration
- Saga pattern implementation for distributed transaction management
- Idempotent operations with automatic retry and rollback capabilities
- State management with recovery guarantees
- Workflow versioning and evolution support

### 📊 Embedded Evaluations
- **Accuracy Evaluations**: Geographic coordinate precision, spatial relationship correctness
- **Latency Evaluations**: End-to-end response times, cache performance metrics
- **Consistency Evaluations**: Response consistency across queries and time

### 🌐 Mock Enterprise Services
- Azure Data Lake Storage Gen2 simulation
- Azure Cognitive Search with geospatial capabilities
- Azure Key Vault for secrets management
- Service Bus messaging patterns

### 📈 Observability & Governance
- Distributed tracing with OpenTelemetry
- Prometheus metrics with Grafana dashboards
- Structured logging across all components
- AI Foundry integration patterns

## Technology Stack

- **Backend**: Python 3.11+ with FastAPI
- **Database**: PostgreSQL with PostGIS extension
- **Cache**: Redis for session management and query caching
- **Containers**: Docker with multi-stage builds
- **Monitoring**: Prometheus, Grafana, Jaeger
- **Testing**: pytest with comprehensive coverage

## Quick Start

### Prerequisites

- Docker and Docker Compose
- Python 3.11+ (for local development)
- Git

### Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd geospatial-multi-agent-ai
   ```

2. **Set up environment variables**
   ```bash
   cp .env.example .env
   # Edit .env file with your configuration
   ```

3. **Start the services**
   ```bash
   docker-compose up -d
   ```

4. **Initialize the database**
   ```bash
   docker-compose exec api python -m alembic upgrade head
   ```

5. **Access the application**
   - API Documentation: http://localhost:8000/docs
   - Grafana Dashboard: http://localhost:3001 (admin/admin)
   - Jaeger Tracing: http://localhost:16686
   - Prometheus: http://localhost:9090

### Development Setup

For local development without Docker:

1. **Install dependencies**
   ```bash
   pip install poetry
   poetry install
   ```

2. **Start external services**
   ```bash
   docker-compose up -d postgres redis jaeger prometheus grafana
   ```

3. **Run the application**
   ```bash
   poetry run uvicorn api.main:app --reload
   ```

## API Usage

### Query Geospatial Data

```bash
curl -X POST "http://localhost:8000/api/v1/queries/geospatial" \
  -H "Content-Type: application/json" \
  -d '{
    "query_text": "Find all infrastructure within 10km of Seattle downtown",
    "spatial_filter": {
      "type": "point_radius",
      "center": [-122.3321, 47.6062],
      "radius": 10000
    },
    "data_sources": ["geojson", "adls"],
    "max_results": 50
  }'
```

### Health Check

```bash
curl "http://localhost:8000/api/v1/health"
```

### System Status

```bash
curl "http://localhost:8000/api/v1/health/detailed"
```

## Project Structure

```
geospatial-multi-agent-ai/
├── agents/                     # Agent implementations
│   ├── orchestration/         # Saga pattern orchestration
│   ├── data_retrieval/        # Geospatial data processing
│   └── evaluation/            # Quality assessment agents
├── api/                       # FastAPI application
│   ├── routers/              # API route handlers
│   └── middleware/           # Custom middleware
├── core/                      # Core configuration
├── services/                  # Shared services
│   ├── azure_simulation/     # Mock Azure services
│   ├── database/             # Database utilities
│   └── security/             # Security utilities
├── data/                      # Mock data and schemas
│   ├── geojson/              # Sample GeoJSON data
│   ├── metadata/             # Image metadata
│   └── schemas/              # Validation schemas
├── tests/                     # Test suite
├── monitoring/                # Observability configs
└── deployment/                # Docker configurations
```

## Sample Queries

The system supports various types of geospatial queries:

### Infrastructure Queries
- "What infrastructure exists within 5km of these coordinates?"
- "Find all airports in the Seattle metropolitan area"
- "Show me highways connecting San Francisco to San Jose"

### Boundary Queries
- "What administrative boundaries contain this point?"
- "Find all counties within 100km of Yellowstone National Park"
- "List metropolitan areas with population over 1 million"

### Spatial Analysis
- "Calculate the area of overlap between these two regions"
- "Find the shortest path between these locations"
- "What's the population density for this geographic area?"

## Configuration

Key configuration options in `.env`:

```bash
# Database
DATABASE_URL=postgresql+asyncpg://geouser:geopass@localhost:5432/geospatial_db

# Security
SECRET_KEY=your-secret-key-here
ACCESS_TOKEN_EXPIRE_MINUTES=30

# Performance
REDIS_CACHE_TTL=3600
RATE_LIMIT_REQUESTS=100

# Mock Services
MOCK_ADLS_BASE_PATH=./data/mock_adls
MOCK_SEARCH_INDEX_PATH=./data/mock_search_indexes

# Monitoring
JAEGER_AGENT_HOST=localhost
PROMETHEUS_ENABLED=true
```

## Testing

Run the test suite:

```bash
# All tests
poetry run pytest

# With coverage
poetry run pytest --cov=agents --cov=api --cov=services

# Integration tests only
poetry run pytest tests/integration/

# Performance tests
poetry run pytest tests/performance/
```

## Monitoring

### Metrics
- **Application Metrics**: Request latency, error rates, throughput
- **Business Metrics**: Query accuracy, cache hit rates, evaluation scores
- **Infrastructure Metrics**: Database performance, memory usage, disk I/O

### Dashboards
- **System Overview**: High-level system health and performance
- **Agent Performance**: Individual agent metrics and SLA compliance
- **Data Quality**: Evaluation results and quality trends
- **Infrastructure**: Database, cache, and service health

### Alerting
- Response time degradation
- Error rate increases
- Cache hit ratio drops
- Evaluation score decreases

## Security

### Authentication & Authorization
- JWT-based authentication with refresh tokens
- Role-based access control (RBAC)
- API key management for service-to-service communication

### Data Protection
- Encryption at rest and in transit
- Input validation and sanitization
- Secure logging practices (no sensitive data in logs)
- Regular security scans

### Network Security
- TLS 1.3 for all communications
- CORS configuration
- Rate limiting and DDoS protection
- Network segmentation

## Deployment

### Production Deployment

1. **Build production images**
   ```bash
   docker build -f deployment/docker/Dockerfile.api -t geospatial-ai:latest .
   ```

2. **Deploy to Kubernetes**
   ```bash
   kubectl apply -f deployment/kubernetes/
   ```

3. **Configure monitoring**
   ```bash
   kubectl apply -f monitoring/kubernetes/
   ```

### Environment-Specific Configuration

- **Development**: Docker Compose with hot reload
- **Staging**: Kubernetes with reduced resources
- **Production**: Kubernetes with high availability, monitoring, and security

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

### Development Guidelines

- Follow PEP 8 style guidelines
- Write comprehensive tests for new features
- Update documentation for API changes
- Ensure all CI/CD checks pass
- Security review for sensitive changes

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Acknowledgments

- Built using the GitHub Spec-Kit methodology
- Inspired by enterprise AI patterns and best practices
- Leverages open-source geospatial libraries and tools

## Support

For support and questions:
- 📧 Create an issue in the GitHub repository
- 📖 Check the [documentation](docs/)
- 🔍 Search existing issues and discussions

---

**Note**: This is a demonstration system using mock data and simulated Azure services. For production use, replace mock services with actual Azure service integrations and implement appropriate security measures for your environment.