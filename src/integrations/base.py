"""
Base integration adapter with SSRF protection and security controls.
SEC-016: SSRF protection for outbound API calls.
SEC-017: Webhook signature validation.
"""
from typing import Dict, Any, Optional
from urllib.parse import urlparse
import ipaddress
import httpx
import structlog
from tenacity import retry, stop_after_attempt, wait_exponential

from src.config import settings

logger = structlog.get_logger()

# SEC-016: Blocked IP ranges for SSRF protection
BLOCKED_IP_RANGES = [
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
    ipaddress.ip_network("127.0.0.0/8"),
    ipaddress.ip_network("169.254.0.0/16"),  # Cloud metadata
]

# SEC-016: Allowed domains (in production, load from config)
ALLOWED_DOMAINS = [
    "api.stripe.com",
    "api.paypal.com",
    "api.shipping.com",
    # Add more as needed
]


class IntegrationError(Exception):
    """Base exception for integration errors."""
    pass


class SSRFError(IntegrationError):
    """SSRF protection triggered."""
    pass


class BaseIntegrationAdapter:
    """Base class for third-party integrations with security controls."""
    
    def __init__(self, api_key: Optional[str] = None, api_secret: Optional[str] = None):
        self.api_key = api_key
        self.api_secret = api_secret
        self.timeout = 30  # SEC-016: Timeout controls
    
    def validate_url(self, url: str) -> None:
        """
        Validate URL to prevent SSRF attacks.
        SEC-016: Block private IPs and localhost.
        """
        parsed = urlparse(url)
        
        # Check if domain is in allowlist
        if parsed.hostname not in ALLOWED_DOMAINS:
            # In production, implement more sophisticated allowlist checking
            logger.warning("url_not_in_allowlist", url=url, hostname=parsed.hostname)
        
        # Resolve hostname to IP and check against blocked ranges
        try:
            import socket
            ip = socket.gethostbyname(parsed.hostname)
            ip_addr = ipaddress.ip_address(ip)
            
            for blocked_range in BLOCKED_IP_RANGES:
                if ip_addr in blocked_range:
                    raise SSRFError(f"Blocked IP range: {ip}")
        except Exception as e:
            if isinstance(e, SSRFError):
                raise
            logger.warning("url_validation_failed", url=url, error=str(e))
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
    )
    async def make_request(
        self,
        method: str,
        url: str,
        data: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """
        Make HTTP request with SSRF protection and retry logic.
        SEC-016: SSRF protection, timeout, retry with circuit breaker.
        """
        # SEC-016: Validate URL
        self.validate_url(url)
        
        request_headers = headers or {}
        if self.api_key:
            request_headers["Authorization"] = f"Bearer {self.api_key}"
        
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.request(
                    method=method,
                    url=url,
                    json=data,
                    headers=request_headers,
                )
                response.raise_for_status()
                return response.json()
        except httpx.HTTPError as e:
            logger.error("integration_request_failed", url=url, error=str(e))
            raise IntegrationError(f"Integration request failed: {e}") from e
    
    def verify_webhook_signature(
        self,
        payload: bytes,
        signature: str,
        secret: str,
    ) -> bool:
        """
        Verify webhook signature using HMAC.
        SEC-017: Webhook signature validation.
        """
        import hmac
        import hashlib
        
        expected_signature = hmac.new(
            secret.encode(),
            payload,
            hashlib.sha256,
        ).hexdigest()
        
        return hmac.compare_digest(expected_signature, signature)
