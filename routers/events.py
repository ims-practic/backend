from datetime import datetime

from core.permissions import require_roles
from db.session import get_db
from fastapi import APIRouter, Depends, Query
from models.event_logs import EventLog
from models.types import EventType
from models.users import User
from schemas.events import EventRead
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter(prefix="/api/events", tags=["events"])


@router.get("", response_model=list[EventRead])
async def list_events(
    start: datetime | None = None,
    end: datetime | None = None,
    equipment_id: int | None = None,
    user_id: int | None = None,
    sensor_id: int | None = None,
    event_type: EventType | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=100, ge=1, le=500),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles("Operator", "Engineer", "Admin")),
) -> list[EventLog]:
    query = select(EventLog)
    if start is not None:
        query = query.where(EventLog.created_at >= start)
    if end is not None:
        query = query.where(EventLog.created_at <= end)
    if equipment_id is not None:
        query = query.where(EventLog.equipment_id == equipment_id)
    if user_id is not None:
        query = query.where(EventLog.user_id == user_id)
    if sensor_id is not None:
        query = query.where(EventLog.sensor_id == sensor_id)
    if event_type is not None:
        query = query.where(EventLog.event_type == event_type)
    query = (
        query.order_by(EventLog.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
    )
    return list(await db.scalars(query))
