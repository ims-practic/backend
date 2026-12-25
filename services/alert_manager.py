from datetime import UTC, datetime

from fastapi import HTTPException, status
from models.alerts import Alert
from models.types import AlertStatus, EventType
from sqlalchemy.ext.asyncio import AsyncSession

from services.event_logger import log_event


async def acknowledge_alert(db: AsyncSession, alert_id: int, user_id: int) -> Alert:
    alert = await db.get(Alert, alert_id)
    if alert is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Уведомление не найдено")
    if alert.status != AlertStatus.FIRING:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Недопустимое изменение статуса уведомления",
        )
    alert.status = AlertStatus.ACKNOWLEDGED
    alert.acknowledged_at = datetime.now(UTC)
    alert.acknowledged_by_id = user_id
    await log_event(
        db,
        EventType.ALERT_TRIGGERED,
        user_id=user_id,
        sensor_id=alert.sensor_id,
        details={"alert_id": alert.id, "action": "acknowledged"},
    )
    await db.commit()
    await db.refresh(alert)
    return alert


async def resolve_alert(db: AsyncSession, alert_id: int, user_id: int) -> Alert:
    alert = await db.get(Alert, alert_id)
    if alert is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Уведомление не найдено")
    if alert.status != AlertStatus.ACKNOWLEDGED:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Сначала уведомление нужно подтвердить"
        )
    alert.status = AlertStatus.RESOLVED
    alert.resolved_at = datetime.now(UTC)
    await log_event(
        db,
        EventType.ALERT_TRIGGERED,
        user_id=user_id,
        sensor_id=alert.sensor_id,
        details={"alert_id": alert.id, "action": "resolved"},
    )
    await db.commit()
    await db.refresh(alert)
    return alert
