# Deployment Guide: Geospatial Multi-Agent AI System

## Overview

This guide provides step-by-step instructions for deploying the Geospatial Multi-Agent AI System in different environments, from local development to production-ready deployments.

## Table of Contents

- [Prerequisites](#prerequisites)
- [Quick Start (Demo Mode)](#quick-start-demo-mode)
- [Development Deployment](#development-deployment)
- [Docker Deployment](#docker-deployment)
- [Production Deployment](#production-deployment)
- [Troubleshooting](#troubleshooting)

## Prerequisites

### Required Software

- **Python 3.11+** - [Download Python](https://python.org/downloads/)
- **Git** - [Download Git](https://git-scm.com/downloads)
- **Docker & Docker Compose** (for containerized deployment) - [Download Docker](https://docker.com/get-started)

### System Requirements

- **Memory**: Minimum 4GB RAM, Recommended 8GB+
- **Storage**: 2GB free disk space
- **Network**: Internet connection for dependency installation
- **OS**: Windows 10/11, macOS 10.15+, or Linux (Ubuntu 18.04+)

## Quick Start (Demo Mode)

The fastest way to get the system running for demonstration purposes.

### Step 1: Clone and Setup

```bash
# Clone the repository
git clone <repository-url>
cd geospatial-multi-agent-ai

# Copy environment configuration
cp .env.example .env
```

### Step 2: Python Environment Setup

```bash
# Create virtual environment
python -m venv .venv

# Activate virtual environment
# On Windows (Git Bash):
source .venv/Scripts/activate
# On Windows (PowerShell):
.venv\Scripts\Activate.ps1
# On macOS/Linux:
source .venv/bin/activate

# Install dependencies
pip install fastapi uvicorn pydantic structlog
```

### Step 3: Run Demo Application

```bash
# Navigate to project directory
cd geospatial-multi-agent-ai

# Start the demo server
python demo_app.py
```

The system will be available at:
- **API**: http://localhost:8001
- **Interactive Docs**: http://localhost:8001/docs
- **Alternative Docs**: http://localhost:8001/redoc

### Step 4: Verify Installation

```bash
# Test health endpoint
curl http://localhost:8001/api/v1/health

# Expected response:
{
  "status": "healthy",
  "service": "geospatial-multi-agent-ai",
  "version": "0.1.0"
}
```

## Development Deployment

Full development setup with all components and proper dependency management.

### Step 1: Environment Setup

```bash
# Install Poetry (recommended for dependency management)
curl -sSL https://install.python-poetry.org | python3 -

# Install all dependencies
poetry install

# Activate Poetry shell
poetry shell
```

### Step 2: Configuration

Edit `.env` file with your specific settings:

```bash
# Core Configuration
DEBUG=true
ENVIRONMENT=development
SECRET_KEY=your-development-secret-key-here

# Database (optional for development)
DATABASE_URL=postgresql+asyncpg://geouser:geopass@localhost:5432/geospatial_db

# Cache
REDIS_URL=redis://localhost:6379/0
REDIS_CACHE_TTL=3600

# API Settings
API_V1_STR=/api/v1
RATE_LIMIT_REQUESTS=100
RATE_LIMIT_PERIOD=60

# Data Paths
MOCK_ADLS_BASE_PATH=./data/mock_adls
MOCK_SEARCH_INDEX_PATH=./data/mock_search_indexes
GEOJSON_DATA_PATH=./data/geojson
```

### Step 3: Start Development Server

```bash
# Using the main application (requires all dependencies)
uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload

# OR using the simplified demo app
python demo_app.py
```

### Step 4: Development Tools

```bash
# Run tests
poetry run pytest

# Code formatting
poetry run black .
poetry run isort .

# Type checking
poetry run mypy agents/ api/

# Linting
poetry run pylint agents/ api/
```

## Docker Deployment

Containerized deployment for consistency across environments.

### Step 1: Prepare Docker Environment

Ensure Docker Desktop is running:

```bash
# Check Docker status
docker --version
docker-compose --version
```

### Step 2: Infrastructure Services

Start supporting services first:

```bash
# Start PostgreSQL, Redis, Jaeger, Prometheus, Grafana
docker-compose up -d postgres redis jaeger prometheus grafana

# Wait for services to be ready
docker-compose logs postgres
docker-compose logs redis
```

### Step 3: Build and Run Application

```bash
# Build the application image
docker build -f deployment/docker/Dockerfile.api -t geospatial-ai:latest .

# Run the complete stack
docker-compose up -d

# Check service status
docker-compose ps
```

### Step 4: Access Services

- **API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs
- **Grafana**: http://localhost:3001 (admin/admin)
- **Jaeger**: http://localhost:16686
- **Prometheus**: http://localhost:9090

### Step 5: Initialize Database

```bash
# Run database migrations
docker-compose exec api alembic upgrade head

# Load sample data (if available)
docker-compose exec api python scripts/load_sample_data.py
```

## Production Deployment

Production-ready deployment with security, monitoring, and scalability considerations.

### Step 1: Environment Preparation

```bash
# Create production environment file
cp .env.example .env.production

# Edit production configuration
nano .env.production
```

Production `.env.production` settings:

```bash
# Environment
DEBUG=false
ENVIRONMENT=production
SECRET_KEY=<strong-random-secret-key>

# Database
DATABASE_URL=postgresql+asyncpg://user:pass@prod-db:5432/geospatial_prod

# Security
ACCESS_TOKEN_EXPIRE_MINUTES=15
REFRESH_TOKEN_EXPIRE_DAYS=1

# Performance
REDIS_CACHE_TTL=7200
RATE_LIMIT_REQUESTS=50
RATE_LIMIT_PERIOD=60

# Monitoring
JAEGER_AGENT_HOST=jaeger-collector
PROMETHEUS_ENABLED=true
LOG_LEVEL=INFO
```

### Step 2: Build Production Images

```bash
# Build optimized production image
docker build \
  -f deployment/docker/Dockerfile.api \
  --target production \
  -t geospatial-ai:prod \
  .

# Tag for registry
docker tag geospatial-ai:prod your-registry/geospatial-ai:v1.0.0
```

### Step 3: Kubernetes Deployment (Optional)

```bash
# Apply Kubernetes manifests
kubectl apply -f deployment/kubernetes/namespace.yaml
kubectl apply -f deployment/kubernetes/configmap.yaml
kubectl apply -f deployment/kubernetes/secrets.yaml
kubectl apply -f deployment/kubernetes/deployment.yaml
kubectl apply -f deployment/kubernetes/service.yaml
kubectl apply -f deployment/kubernetes/ingress.yaml

# Check deployment status
kubectl get pods -n geospatial-ai
kubectl get services -n geospatial-ai
```

### Step 4: SSL/TLS Configuration

```bash
# Generate SSL certificates (using Let's Encrypt)
certbot certonly --nginx -d your-domain.com

# Update nginx configuration
nano /etc/nginx/sites-available/geospatial-ai
```

Sample nginx configuration:

```nginx
server {
    listen 443 ssl;
    server_name your-domain.com;

    ssl_certificate /etc/letsencrypt/live/your-domain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/your-domain.com/privkey.pem;

    location / {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

### Step 5: Monitoring Setup

```bash
# Start monitoring stack
docker-compose -f docker-compose.prod.yml up -d prometheus grafana jaeger

# Import Grafana dashboards
curl -X POST \
  http://admin:admin@localhost:3001/api/dashboards/db \
  -H "Content-Type: application/json" \
  -d @monitoring/grafana/dashboards/system-overview.json
```

### Step 6: Backup Configuration

```bash
# Setup automated backups
crontab -e

# Add backup jobs
0 2 * * * /opt/geospatial-ai/scripts/backup-database.sh
0 3 * * * /opt/geospatial-ai/scripts/backup-data.sh
```

## Health Checks and Monitoring

### Application Health Checks

```bash
# Basic health check
curl http://localhost:8001/api/v1/health

# Detailed health check
curl http://localhost:8001/api/v1/health/detailed

# System metrics
curl http://localhost:8001/api/v1/admin/metrics
```

### Infrastructure Health Checks

```bash
# Docker services
docker-compose ps

# Container logs
docker-compose logs api
docker-compose logs postgres
docker-compose logs redis

# Resource usage
docker stats
```

## Scaling Considerations

### Horizontal Scaling

```bash
# Scale API instances
docker-compose up -d --scale api=3

# Load balancer configuration (nginx)
upstream geospatial_api {
    server api:8000;
    server api:8000;
    server api:8000;
}
```

### Database Scaling

```bash
# Read replicas
docker-compose -f docker-compose.scale.yml up -d postgres-replica

# Connection pooling
pip install pgbouncer
```

## Security Hardening

### Application Security

1. **Environment Variables**: Store secrets in secure vault
2. **API Rate Limiting**: Configure appropriate limits
3. **Input Validation**: Enable strict validation
4. **HTTPS Only**: Force SSL/TLS encryption
5. **CORS Configuration**: Restrict allowed origins

### Infrastructure Security

1. **Network Isolation**: Use Docker networks
2. **Firewall Rules**: Restrict port access
3. **Security Updates**: Regular system updates
4. **Monitoring**: Enable security monitoring
5. **Backup Encryption**: Encrypt backup data

## Troubleshooting

### Common Issues

#### 1. Port Already in Use

```bash
# Find process using port
netstat -tulpn | grep :8000

# Kill process
kill -9 <PID>

# Or use different port
python demo_app.py --port 8001
```

#### 2. Database Connection Issues

```bash
# Check database status
docker-compose logs postgres

# Test connection
psql -h localhost -p 5432 -U geouser -d geospatial_db

# Reset database
docker-compose down postgres
docker volume rm geospatial-multi-agent-ai_postgres_data
docker-compose up -d postgres
```

#### 3. Import Errors

```bash
# Check virtual environment
which python
pip list

# Reinstall dependencies
pip install --force-reinstall -r requirements.txt
```

#### 4. Memory Issues

```bash
# Check memory usage
docker stats

# Increase Docker memory allocation
# Docker Desktop -> Settings -> Resources -> Memory
```

### Log Analysis

```bash
# Application logs
tail -f logs/application.log

# Docker logs
docker-compose logs -f api

# System logs
journalctl -u docker -f
```

### Performance Tuning

```bash
# Database optimization
EXPLAIN ANALYZE SELECT * FROM spatial_data WHERE ...;

# Cache monitoring
redis-cli monitor

# Application profiling
python -m cProfile -o profile.stats demo_app.py
```

## Maintenance

### Regular Tasks

1. **Daily**: Monitor health checks and logs
2. **Weekly**: Review performance metrics
3. **Monthly**: Update dependencies and security patches
4. **Quarterly**: Review and update documentation

### Update Procedures

```bash
# Backup before updates
./scripts/backup-all.sh

# Update dependencies
poetry update

# Run tests
poetry run pytest

# Deploy updates
docker-compose down
docker-compose build
docker-compose up -d

# Verify deployment
curl http://localhost:8001/api/v1/health
```

## Support and Resources

- **Documentation**: `/docs` endpoint
- **Health Checks**: `/api/v1/health` endpoints
- **Metrics**: Prometheus metrics at `:8001/metrics`
- **Logs**: Structured JSON logs in `/logs` directory
- **Source Code**: Well-documented Python codebase

For additional support, refer to:
- Project README.md
- API documentation at `/docs`
- Architecture documentation in `/docs/architecture.md`
- Troubleshooting guide in this document