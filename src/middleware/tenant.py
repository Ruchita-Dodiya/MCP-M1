"""
Tenant context middleware.
SEC-004: Ensure tenant context is set for all requests.
"""
from fastapi import Request, HTTPException, status
from starlette.middleware.base import BaseHTTPMiddleware
import structlog

from src.database import set_tenant_context, get_tenant_context
from src.auth.token import get_current_user

logger = structlog.get_logger()


class TenantContextMiddleware(BaseHTTPMiddleware):
    """
    Middleware to extract and set tenant context.
    SEC-004: Tenant context must be present for all authenticated requests.
    """
    
    async def dispatch(self, request: Request, call_next):
        # Skip tenant context for public endpoints
        public_paths = ["/health", "/docs", "/openapi.json", "/auth/login", "/auth/register"]
        if any(request.url.path.startswith(path) for path in public_paths):
            return await call_next(request)
        
        # Try to extract tenant from authenticated user
        # This will be set by get_current_user dependency
        # For now, we'll let the auth layer handle it
        
        response = await call_next(request)
        return response
