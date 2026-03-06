"""
Analytics and reporting service with secure exports.
SEC-018: Export access controls and row limits.
"""
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func, and_
from datetime import datetime, timedelta
import structlog
import uuid

from src.models.order import Order, OrderStatus
from src.models.user import User
from src.auth.authorization import check_permission
from src.models.audit import AuditLog, AuditAction

logger = structlog.get_logger()


class AnalyticsService:
    """Analytics and reporting with tenant isolation."""
    
    # SEC-018: Export row limits to prevent mass exfiltration
    MAX_EXPORT_ROWS = 10000
    
    @staticmethod
    def get_order_analytics(
        db: Session,
        tenant_id: str,
        current_user: User,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> Dict[str, Any]:
        """
        Get order analytics for tenant.
        SEC-004: Tenant-scoped data only.
        SEC-005: Authorization check.
        """
        # SEC-005: Check permission
        if not check_permission(current_user, tenant_id):
            raise PermissionError("Insufficient permissions")
        
        # SEC-004: Filter by tenant_id
        query = db.query(Order).filter(Order.tenant_id == uuid.UUID(tenant_id))
        
        if start_date:
            query = query.filter(Order.created_at >= start_date)
        if end_date:
            query = query.filter(Order.created_at <= end_date)
        
        # Aggregations
        total_orders = query.count()
        total_revenue = db.query(func.sum(Order.total_amount)).filter(
            and_(
                Order.tenant_id == uuid.UUID(tenant_id),
                Order.status == OrderStatus.COMPLETED,
            )
        ).scalar() or 0
        
        # Status breakdown
        status_counts = db.query(
            Order.status,
            func.count(Order.id).label("count"),
        ).filter(
            Order.tenant_id == uuid.UUID(tenant_id),
        ).group_by(Order.status).all()
        
        return {
            "tenant_id": tenant_id,
            "period": {
                "start": start_date.isoformat() if start_date else None,
                "end": end_date.isoformat() if end_date else None,
            },
            "total_orders": total_orders,
            "total_revenue": float(total_revenue),
            "status_breakdown": {status.value: count for status, count in status_counts},
        }
    
    @staticmethod
    def export_orders(
        db: Session,
        tenant_id: str,
        current_user: User,
        format: str = "csv",
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> Dict[str, Any]:
        """
        Export orders with access controls and row limits.
        SEC-018: Access control, row limits, signed URLs.
        """
        # SEC-005: Check permission
        if not check_permission(current_user, tenant_id):
            raise PermissionError("Insufficient permissions")
        
        # SEC-004: Filter by tenant_id
        query = db.query(Order).filter(Order.tenant_id == uuid.UUID(tenant_id))
        
        if start_date:
            query = query.filter(Order.created_at >= start_date)
        if end_date:
            query = query.filter(Order.created_at <= end_date)
        
        # SEC-018: Enforce row limit
        total_rows = query.count()
        if total_rows > AnalyticsService.MAX_EXPORT_ROWS:
            raise ValueError(
                f"Export exceeds maximum row limit of {AnalyticsService.MAX_EXPORT_ROWS}. "
                f"Please narrow your date range."
            )
        
        orders = query.limit(AnalyticsService.MAX_EXPORT_ROWS).all()
        
        # Generate export file (simplified - in production, use S3 presigned URLs)
        export_id = str(uuid.uuid4())
        # In production, upload to S3 and generate presigned URL with expiration
        
        # SEC-014: Log export request
        audit_log = AuditLog(
            tenant_id=uuid.UUID(tenant_id),
            user_id=current_user.id,
            action=AuditAction.EXPORT,
            resource_type="order",
            details={
                "export_id": export_id,
                "format": format,
                "row_count": len(orders),
            },
            outcome="success",
        )
        db.add(audit_log)
        db.commit()
        
        logger.info(
            "export_generated",
            export_id=export_id,
            tenant_id=tenant_id,
            user_id=str(current_user.id),
            row_count=len(orders),
        )
        
        # SEC-018: Return signed, time-limited URL (simplified)
        expires_at = datetime.utcnow() + timedelta(hours=1)
        
        return {
            "export_id": export_id,
            "download_url": f"/api/exports/{export_id}/download",  # In production, presigned S3 URL
            "expires_at": expires_at.isoformat(),
            "row_count": len(orders),
            "format": format,
        }
