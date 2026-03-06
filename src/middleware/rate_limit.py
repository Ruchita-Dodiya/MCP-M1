"""
Rate limiting middleware.
SEC-020: Per-tenant and per-user rate limiting.
"""
from fastapi import Request, HTTPException, status
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response
import time
import redis
import structlog

from src.config import settings
from src.database import get_tenant_context

logger = structlog.get_logger()

# Redis client for rate limiting
redis_client = redis.from_url(settings.redis_url, decode_responses=True)


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Rate limiting per-tenant and per-user.
    SEC-020: Prevent abuse with rate limits.
    """
    
    async def dispatch(self, request: Request, call_next):
        # Skip rate limiting for health checks
        if request.url.path in ["/health", "/docs", "/openapi.json"]:
            return await call_next(request)
        
        # Get tenant and user context
        tenant_id = get_tenant_context()
        user_id = request.state.get("user_id")
        
        # Rate limit key
        if tenant_id:
            limit_key = f"rate_limit:tenant:{tenant_id}"
        elif user_id:
            limit_key = f"rate_limit:user:{user_id}"
        else:
            limit_key = f"rate_limit:ip:{request.client.host if request.client else 'unknown'}"
        
        # Check rate limit
        current = redis_client.incr(limit_key)
        if current == 1:
            # Set expiration on first request
            redis_client.expire(limit_key, 60)  # 1 minute window
        
        # SEC-020: Enforce rate limits
        limit = settings.rate_limit_per_minute
        if current > limit:
            logger.warning(
                "rate_limit_exceeded",
                key=limit_key,
                current=current,
                limit=limit,
            )
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded",
                headers={"Retry-After": "60"},
            )
        
        # Add rate limit headers
        response: Response = await call_next(request)
        response.headers["X-RateLimit-Limit"] = str(limit)
        response.headers["X-RateLimit-Remaining"] = str(max(0, limit - current))
        response.headers["X-RateLimit-Reset"] = str(int(time.time()) + 60)
        
        return response
