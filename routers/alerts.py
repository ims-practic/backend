from core.permissions import require_roles
from db.session import get_db
from fastapi import APIRouter, Depends, HTTPException, Query
from models.alerts import Alert
from models.types import AlertStatus
from models.users import User
from schemas.alerts import AlertRead
from services.alert_manager import acknowledge_alert, resolve_alert
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from websocket.manager import connection_manager

router = APIRouter(prefix="/api/alerts", tags=["alerts"])


@router.get("", response_model=list[AlertRead])
async def list_alerts(
    status_filter: AlertStatus | None = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles("Operator", "Engineer", "Admin")),
) -> list[Alert]:
    query = select(Alert)
    if status_filter is not None:
        query = query.where(Alert.status == status_filter)
    query = (
        query.order_by(Alert.triggered_at.desc()).offset((page - 1) * page_size).limit(page_size)
    )
    return list(await db.scalars(query))


@router.get("/{alert_id}", response_model=AlertRead)
async def get_alert(
    alert_id: int,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles("Operator", "Engineer", "Admin")),
) -> Alert:
    alert = await db.get(Alert, alert_id)
    if alert is None:
        raise HTTPException(status_code=404, detail="Уведомление не найдено")
    return alert


@router.post("/{alert_id}/acknowledge", response_model=AlertRead)
async def acknowledge(
    alert_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles("Operator", "Engineer", "Admin")),
) -> Alert:
    alert = await acknowledge_alert(db, alert_id, current_user.id)
    await connection_manager.broadcast(
        {"type": "alert.updated", "data": {"alert_id": alert.id, "status": alert.status.value}}
    )
    return alert


@router.post("/{alert_id}/resolve", response_model=AlertRead)
async def resolve(
    alert_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles("Engineer", "Admin")),
) -> Alert:
    alert = await resolve_alert(db, alert_id, current_user.id)
    await connection_manager.broadcast(
        {"type": "alert.updated", "data": {"alert_id": alert.id, "status": alert.status.value}}
    )
    return alert
