# Deployment Guide

## Prerequisites

- Python 3.11+
- PostgreSQL 14+
- Redis 6+
- Docker (optional)

## Setup

1. **Install dependencies:**
```bash
pip install -r requirements.txt
```

2. **Configure environment:**
```bash
cp .env.example .env
# Edit .env with your configuration
```

3. **Run database migrations:**
```bash
alembic upgrade head
```

4. **Start the application:**
```bash
uvicorn src.main:app --host 0.0.0.0 --port 8000
```

## Production Deployment

### Environment Variables

All secrets must be loaded from a secret manager (AWS Secrets Manager, Azure Key Vault, etc.):

- `DATABASE_URL`: PostgreSQL connection string
- `SECRET_KEY`: JWT secret key (minimum 32 characters)
- `REDIS_URL`: Redis connection string
- External service API keys (payment gateway, shipping provider)

### Security Checklist

- [ ] All secrets loaded from secret manager
- [ ] DEBUG=false in production
- [ ] TLS/HTTPS enabled
- [ ] Security headers configured
- [ ] Rate limiting enabled
- [ ] Audit logging enabled
- [ ] Database encryption at rest
- [ ] Regular security updates

### Docker Deployment

```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Multi-Region Deployment

1. Deploy application to each region
2. Configure region-specific databases
3. Set up region-aware routing
4. Replicate secrets per region
5. Configure cross-region failover

## Monitoring

- Application logs: Structured JSON logs with correlation IDs
- Metrics: API latency, error rates, tenant usage
- Alerts: Failed authentication, rate limit violations, integration failures

## Backup and Recovery

- Automated database backups with retention policy
- Test restore procedures regularly
- Encrypted backups stored in secure location
