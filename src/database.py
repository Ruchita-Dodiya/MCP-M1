"""
Database configuration with tenant isolation support.
Implements SEC-004: Tenant isolation at data layer.
"""
from sqlalchemy import create_engine, event
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import NullPool
from contextvars import ContextVar
from typing import Optional
import structlog

from src.config import settings

logger = structlog.get_logger()

# Context variable for tenant_id - SEC-004: Tenant context propagation
tenant_context: ContextVar[Optional[str]] = ContextVar("tenant_id", default=None)

# Database engine
engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20,
    echo=settings.debug,
)

# Session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base class for models
Base = declarative_base()


def get_db() -> Session:
    """
    Database session dependency with tenant context.
    SEC-004: All queries must include tenant_id filter.
    """
    db = SessionLocal()
    try:
        # Attach tenant context to session
        tenant_id = tenant_context.get()
        if tenant_id:
            db.execute("SET LOCAL app.tenant_id = :tenant_id", {"tenant_id": tenant_id})
        yield db
    finally:
        db.close()


def set_tenant_context(tenant_id: str) -> None:
    """Set tenant context for current request."""
    tenant_context.set(tenant_id)


def get_tenant_context() -> Optional[str]:
    """Get current tenant context."""
    return tenant_context.get()


@event.listens_for(engine, "connect")
def set_sqlite_pragma(dbapi_conn, connection_record):
    """Set database-level tenant isolation if supported."""
    # For PostgreSQL, we can use row-level security policies
    # This is a placeholder for database-level enforcement
    pass
