"""
Main FastAPI application with security middleware and routes.
"""
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
import structlog
import uuid
import traceback

from src.config import settings
from src.database import engine, Base
from src.middleware.security import SecurityHeadersMiddleware
from src.middleware.rate_limit import RateLimitMiddleware
from src.middleware.audit import AuditMiddleware
from src.api import auth, orders, analytics, admin

# Configure structured logging
structlog.configure(
    processors=[
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.JSONRenderer() if settings.log_format == "json" else structlog.dev.ConsoleRenderer(),
    ],
    wrapper_class=structlog.make_filtering_bound_logger(settings.log_level),
)

logger = structlog.get_logger()

# Create FastAPI app
app = FastAPI(
    title="Multi-Tenant Enterprise Platform",
    description="Production-ready multi-tenant SaaS platform",
    version="1.0.0",
    docs_url="/docs" if settings.debug else None,
    redoc_url="/redoc" if settings.debug else None,
)

# CORS middleware - SEC-024: Not overly permissive
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)

# Security middleware - SEC-024: Security headers
app.add_middleware(SecurityHeadersMiddleware)

# Rate limiting middleware - SEC-020: Abuse protection
app.add_middleware(RateLimitMiddleware)

# Audit logging middleware - SEC-014: Audit all sensitive operations
app.add_middleware(AuditMiddleware)


# Request correlation ID middleware
@app.middleware("http")
async def add_correlation_id(request: Request, call_next):
    """Add correlation ID to requests for tracing."""
    correlation_id = request.headers.get("X-Correlation-ID", str(uuid.uuid4()))
    request.state.correlation_id = correlation_id
    
    response = await call_next(request)
    response.headers["X-Correlation-ID"] = correlation_id
    return response


# Error handlers - SEC-019: Safe error messages
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Handle validation errors with safe messages."""
    logger.warning("validation_error", path=request.url.path, errors=exc.errors())
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"detail": "Validation error", "errors": exc.errors()},
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handle general exceptions with safe messages."""
    logger.error(
        "unhandled_exception",
        path=request.url.path,
        error=str(exc),
        traceback=traceback.format_exc(),
    )
    
    # SEC-019: Don't expose stack traces in production
    if settings.debug:
        detail = {"detail": str(exc), "traceback": traceback.format_exc()}
    else:
        detail = {"detail": "An internal error occurred"}
    
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=detail,
    )


# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "environment": settings.environment}


# Include routers
app.include_router(auth.router)
app.include_router(orders.router)
app.include_router(analytics.router)
app.include_router(admin.router)


# Startup event
@app.on_event("startup")
async def startup_event():
    """Initialize application on startup."""
    logger.info("application_starting", environment=settings.environment)
    
    # Create database tables (in production, use migrations)
    if settings.debug:
        Base.metadata.create_all(bind=engine)
    
    logger.info("application_started")


# Shutdown event
@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown."""
    logger.info("application_shutting_down")
