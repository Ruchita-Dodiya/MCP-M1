"""
Security tests for integrations.
SEC-016: SSRF protection.
"""
import pytest
from src.integrations.base import BaseIntegrationAdapter, SSRFError


def test_ssrf_protection():
    """
    SEC-016: Test that SSRF attacks are blocked.
    """
    adapter = BaseIntegrationAdapter()
    
    # Private IP should be blocked
    with pytest.raises(SSRFError):
        adapter.validate_url("http://10.0.0.1/api")
    
    # Localhost should be blocked
    with pytest.raises(SSRFError):
        adapter.validate_url("http://127.0.0.1/api")
    
    # Cloud metadata endpoint should be blocked
    with pytest.raises(SSRFError):
        adapter.validate_url("http://169.254.169.254/metadata")
    
    # Valid external URL should pass (if in allowlist)
    # Note: This would need actual domain resolution in production
    # adapter.validate_url("https://api.stripe.com/v1/charges")
