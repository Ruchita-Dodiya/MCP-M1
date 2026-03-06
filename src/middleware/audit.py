"""
Audit logging middleware.
SEC-014: Log all sensitive operations.
"""
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from sqlalchemy.orm import Session
import structlog
import json

from src.database import SessionLocal, get_tenant_context
from src.models.audit import AuditLog, AuditAction

logger = structlog.get_logger()


class AuditMiddleware(BaseHTTPMiddleware):
    """
    Audit logging for sensitive operations.
    SEC-014: Capture full context for audit logs.
    """
    
    # Sensitive endpoints that require audit logging
    AUDIT_PATHS = {
        "/api/orders": ["POST", "PUT", "DELETE"],
        "/api/users": ["POST", "PUT", "DELETE"],
        "/api/exports": ["POST"],
        "/api/admin": ["POST", "PUT", "DELETE"],
    }
    
    async def dispatch(self, request: Request, call_next):
        # Check if this endpoint requires audit logging
        should_audit = False
        for path_prefix, methods in self.AUDIT_PATHS.items():
            if request.url.path.startswith(path_prefix) and request.method in methods:
                should_audit = True
                break
        
        response = await call_next(request)
        
        # Audit sensitive operations
        if should_audit and response.status_code < 500:
            try:
                await self._log_audit_event(request, response)
            except Exception as e:
                # Don't fail the request if audit logging fails
                logger.error("audit_logging_failed", error=str(e))
        
        return response
    
    async def _log_audit_event(self, request: Request, response) -> None:
        """Log audit event to database."""
        db: Session = SessionLocal()
        try:
            # Extract context
            tenant_id = get_tenant_context()
            user_id = request.state.get("user_id")  # Set by auth middleware
            
            # Determine action type
            action = AuditAction.UPDATE
            if request.method == "POST":
                action = AuditAction.CREATE
            elif request.method == "DELETE":
                action = AuditAction.DELETE
            
            # Extract resource info from path
            resource_type = request.url.path.split("/")[-1] if "/" in request.url.path else "unknown"
            
            # Create audit log entry
            audit_log = AuditLog(
                tenant_id=tenant_id,
                user_id=user_id,
                action=action,
                resource_type=resource_type,
                ip_address=request.client.host if request.client else None,
                user_agent=request.headers.get("user-agent"),
                request_id=request.state.get("correlation_id"),
                outcome="success" if response.status_code < 400 else "failure",
            )
            
            db.add(audit_log)
            db.commit()
        except Exception as e:
            db.rollback()
            raise
        finally:
            db.close()
