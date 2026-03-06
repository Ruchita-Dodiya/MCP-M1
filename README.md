# Multi-Tenant Enterprise Platform

A production-ready, secure multi-tenant enterprise SaaS platform with comprehensive security controls, tenant isolation, and operational excellence.

## Features

- **Multi-Tenant Architecture**: Strict tenant isolation at data, API, and service layers
- **User Onboarding**: Registration, email verification, profile management, tenant assignment
- **Order Processing**: Complete order lifecycle with state machine, validation, and audit trails
- **Analytics & Reporting**: Tenant-scoped analytics with secure export capabilities
- **Third-Party Integrations**: Payment gateways, shipping providers with SSRF protection
- **Operations Dashboards**: Cross-tenant views with elevated privilege controls
- **Multi-Region Support**: Data residency and region-aware routing

## Security Features

- Authentication with JWT, MFA support, and secure session management
- Role-based access control (RBAC) with tenant-scoped permissions
- Comprehensive audit logging for all sensitive operations
- Input validation and injection prevention
- SSRF protection for outbound API calls
- Webhook signature validation and replay protection
- Rate limiting per-tenant and per-user
- Encrypted data in transit and at rest
- Secrets management via external secret manager

## Architecture

```
src/
├── api/              # API routes and controllers
├── services/         # Business logic modules
├── auth/             # Authentication and authorization
├── data/             # Database models and repositories
├── integrations/     # Third-party adapters
├── workers/          # Background job handlers
├── middleware/       # Auth, rate limiting, tenant context
├── validation/       # Input validation schemas
├── audit/            # Audit logging service
├── config/           # Configuration management
└── utils/            # Shared utilities

tests/
├── unit/             # Unit tests
├── integration/      # Integration tests
├── security/         # Security-focused tests
└── performance/      # Performance tests
```

## Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Configure environment variables (see `.env.example`)

3. Run database migrations:
```bash
alembic upgrade head
```

4. Start the application:
```bash
uvicorn src.main:app --host 0.0.0.0 --port 8000
```

## Environment Variables

- `DATABASE_URL`: PostgreSQL connection string
- `REDIS_URL`: Redis connection string for caching and rate limiting
- `SECRET_KEY`: JWT secret key (use secret manager in production)
- `ALGORITHM`: JWT algorithm (default: HS256)
- `ACCESS_TOKEN_EXPIRE_MINUTES`: Token expiration time
- `ENVIRONMENT`: Environment (development, staging, production)

## Testing

Run all tests:
```bash
pytest
```

Run security tests:
```bash
pytest tests/security/
```

## Security Requirements

This codebase implements 25 security requirements (SEC-001 through SEC-025) covering:
- Authentication and session management
- Authorization and tenant isolation
- Input validation and injection prevention
- Data protection and encryption
- Audit logging and monitoring
- Integration security
- Rate limiting and abuse protection

See `docs/security_requirements.md` for detailed security documentation.

## License

Proprietary - Enterprise License
