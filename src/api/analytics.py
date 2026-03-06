"""
Analytics and reporting API endpoints.
SEC-018: Export access controls and row limits.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from datetime import datetime
from typing import Optional
import structlog

from src.database import get_db
from src.auth.token import get_current_user
from src.models.user import User
from src.services.analytics_service import AnalyticsService
from src.validation.schemas import AnalyticsQuery, ExportRequest

logger = structlog.get_logger()
router = APIRouter(prefix="/api/analytics", tags=["analytics"])


@router.get("/orders", response_model=dict)
async def get_order_analytics(
    query: AnalyticsQuery = Depends(),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Get order analytics for tenant.
    SEC-004: Tenant-scoped data.
    SEC-005: Authorization check.
    """
    tenant_id = str(current_user.tenant_id)
    
    try:
        analytics = AnalyticsService.get_order_analytics(
            db=db,
            tenant_id=tenant_id,
            current_user=current_user,
            start_date=query.start_date,
            end_date=query.end_date,
        )
        return analytics
    except PermissionError:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions",
        )


@router.post("/exports", response_model=dict)
async def create_export(
    export_request: ExportRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Create data export.
    SEC-018: Access control, row limits, signed URLs.
    """
    tenant_id = str(current_user.tenant_id)
    
    try:
        export = AnalyticsService.export_orders(
            db=db,
            tenant_id=tenant_id,
            current_user=current_user,
            format=export_request.format,
            start_date=export_request.start_date,
            end_date=export_request.end_date,
        )
        return export
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except PermissionError:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions",
        )
