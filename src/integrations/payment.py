"""
Payment gateway integration adapter.
"""
from typing import Dict, Any, Optional
import structlog

from src.integrations.base import BaseIntegrationAdapter, IntegrationError

logger = structlog.get_logger()


class PaymentGatewayAdapter(BaseIntegrationAdapter):
    """Payment gateway integration with security controls."""
    
    def __init__(self, api_key: str, api_secret: str):
        super().__init__(api_key, api_secret)
        self.base_url = "https://api.paymentgateway.com"  # Replace with actual gateway
    
    async def process_payment(
        self,
        amount: float,
        currency: str,
        order_id: str,
        customer_email: str,
    ) -> Dict[str, Any]:
        """
        Process payment through gateway.
        SEC-016: SSRF protection via base class.
        """
        url = f"{self.base_url}/v1/charges"
        
        data = {
            "amount": int(amount * 100),  # Convert to cents
            "currency": currency.lower(),
            "order_id": order_id,
            "customer_email": customer_email,
        }
        
        try:
            response = await self.make_request("POST", url, data=data)
            return {
                "transaction_id": response.get("id"),
                "status": response.get("status"),
                "amount": response.get("amount"),
            }
        except IntegrationError as e:
            logger.error("payment_processing_failed", order_id=order_id, error=str(e))
            raise
    
    async def refund_payment(
        self,
        transaction_id: str,
        amount: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Process refund."""
        url = f"{self.base_url}/v1/refunds"
        
        data = {"transaction_id": transaction_id}
        if amount:
            data["amount"] = int(amount * 100)
        
        response = await self.make_request("POST", url, data=data)
        return {
            "refund_id": response.get("id"),
            "status": response.get("status"),
        }
