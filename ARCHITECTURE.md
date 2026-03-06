# Architecture Overview

## System Architecture

This is a production-ready, multi-tenant enterprise SaaS platform built with FastAPI, PostgreSQL, and Redis.

## Key Components

### 1. API Layer (`src/api/`)
- **auth.py**: Authentication endpoints (login, register)
- **orders.py**: Order management endpoints
- **analytics.py**: Analytics and reporting endpoints
- **admin.py**: Admin operations dashboard with cross-tenant access

### 2. Services Layer (`src/services/`)
- **user_service.py**: User onboarding and management
- **order_service.py**: Order processing with state machine
- **analytics_service.py**: Analytics and secure exports

### 3. Authentication & Authorization (`src/auth/`)
- **password.py**: Password hashing (bcrypt)
- **token.py**: JWT token creation and validation
- **authorization.py**: RBAC and tenant-scoped access control

### 4. Data Models (`src/models/`)
- **user.py**: User and Tenant models
- **order.py**: Order and OrderItem models with state machine
- **audit.py**: Audit log model for compliance

### 5. Integrations (`src/integrations/`)
- **base.py**: Base integration adapter with SSRF protection
- **payment.py**: Payment gateway integration

### 6. Middleware (`src/middleware/`)
- **security.py**: Security headers (CSP, HSTS, etc.)
- **rate_limit.py**: Per-tenant and per-user rate limiting
- **audit.py**: Audit logging for sensitive operations
- **tenant.py**: Tenant context propagation

### 7. Validation (`src/validation/`)
- **schemas.py**: Pydantic schemas for input validation

## Security Features

### Tenant Isolation (SEC-004)
- All database queries include `tenant_id` filter
- Tenant context propagated through request lifecycle
- Cross-tenant access requires explicit authorization

### Authentication (SEC-001, SEC-002, SEC-003)
- JWT-based authentication with short expiration
- Password hashing with bcrypt
- Refresh token rotation

### Authorization (SEC-005, SEC-006, SEC-007)
- Role-based access control (RBAC)
- Deny-by-default policy
- Cross-tenant access with justification and audit logging

### Input Validation (SEC-008, SEC-009, SEC-010)
- Pydantic schemas for all inputs
- Parameterized queries to prevent SQL injection
- Output encoding to prevent XSS

### Integration Security (SEC-016, SEC-017)
- SSRF protection for outbound API calls
- Webhook signature validation
- Replay attack prevention

### Export Security (SEC-018)
- Access-controlled exports
- Row limits to prevent mass exfiltration
- Signed, time-limited download URLs

### Rate Limiting (SEC-020)
- Per-tenant rate limiting
- Per-user rate limiting
- Redis-based sliding window

### Audit Logging (SEC-014)
- All sensitive operations logged
- Full context captured (tenant, user, action, IP, timestamp)
- Compliance-ready audit trails

## Data Flow

1. **Request** → API Gateway
2. **Authentication** → Token validation, extract user/tenant
3. **Authorization** → RBAC check, tenant context set
4. **Service Layer** → Business logic with tenant filtering
5. **Data Layer** → Database queries with tenant_id filter
6. **Response** → Audit logging, security headers

## Database Schema

### Core Tables
- `tenants`: Organization/tenant information
- `users`: User accounts with tenant association
- `orders`: Orders with tenant isolation
- `order_items`: Order line items
- `audit_logs`: Comprehensive audit trail

### Indexes
- All tenant_id columns indexed for performance
- Composite indexes for common query patterns
- Unique constraints for idempotency keys

## Testing

### Test Coverage
- **Unit Tests**: Business logic, validation, state transitions
- **Integration Tests**: API endpoints with tenant context
- **Security Tests**: Tenant isolation, authorization, injection prevention
- **Abuse Tests**: Rate limiting, enumeration prevention

## Deployment

### Requirements
- Python 3.11+
- PostgreSQL 14+
- Redis 6+
- Secret manager (AWS Secrets Manager, Azure Key Vault, etc.)

### Multi-Region Support
- Region-aware routing
- Tenant data residency
- Cross-region failover

## Compliance

This platform implements controls for:
- **GDPR**: Data residency, right to deletion, audit trails
- **SOC2**: Access controls, audit logging, encryption
- **PCI-DSS**: Payment data encryption (if processing payments)

## Next Steps

1. Configure secret manager integration
2. Set up production database
3. Configure monitoring and alerting
4. Run security tests
5. Conduct penetration testing
6. Set up CI/CD pipeline
7. Deploy to production
