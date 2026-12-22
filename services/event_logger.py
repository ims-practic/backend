from typing import Any

from models.event_logs import EventLog
from models.types import EventType
from sqlalchemy.ext.asyncio import AsyncSession


async def log_event(
    db: AsyncSession,
    event_type: EventType,
    *,
    user_id: int | None = None,
    equipment_id: int | None = None,
    sensor_id: int | None = None,
    details: dict[str, Any] | None = None,
) -> EventLog:
    event = EventLog(
        event_type=event_type,
        user_id=user_id,
        equipment_id=equipment_id,
        sensor_id=sensor_id,
        details=details,
    )
    db.add(event)
    await db.flush()
    return event
