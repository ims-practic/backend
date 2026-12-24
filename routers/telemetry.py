from datetime import UTC, datetime, timedelta

from core.permissions import require_roles
from db.session import get_db
from fastapi import APIRouter, Depends, HTTPException, Query
from models.sensors import Sensor
from models.telemetry import Telemetry
from models.types import EventType
from models.users import User
from schemas.telemetry import TelemetryCreate, TelemetryRead
from services.event_logger import log_event
from services.telemetry import process_telemetry
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from websocket.manager import connection_manager

router = APIRouter(prefix="/api", tags=["telemetry"])


@router.post("/telemetry", response_model=TelemetryRead)
async def create_telemetry(
    payload: TelemetryCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles("Engineer", "Admin")),
) -> Telemetry:
    sensor = await db.get(Sensor, payload.sensor_id)
    if sensor is None:
        raise HTTPException(status_code=404, detail="Sensor not found")
    if not sensor.is_enabled:
        raise HTTPException(status_code=409, detail="Sensor is disabled")
    telemetry, alert = await process_telemetry(db, sensor, payload.value, payload.measured_at)
    await log_event(
        db,
        EventType.TELEMETRY_RECEIVED,
        sensor_id=sensor.id,
        details={"telemetry_id": telemetry.id, "quality": telemetry.quality.value},
    )
    await db.commit()
    await db.refresh(telemetry)
    await connection_manager.broadcast(
        {
            "type": "telemetry.updated",
            "data": {
                "sensor_id": telemetry.sensor_id,
                "value": float(telemetry.value),
                "quality": telemetry.quality.value,
                "measured_at": telemetry.measured_at.isoformat(),
            },
        }
    )
    if alert is not None:
        await connection_manager.broadcast(
            {
                "type": "alert.created",
                "data": {
                    "alert_id": alert.id,
                    "sensor_id": alert.sensor_id,
                    "severity": alert.severity.value,
                    "status": alert.status.value,
                },
            }
        )
    return telemetry


@router.get("/telemetry", response_model=list[TelemetryRead])
async def list_telemetry(
    sensor_id: int | None = None,
    last_minutes: int | None = Query(default=None, ge=1),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=100, ge=1, le=500),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles("Operator", "Engineer", "Admin")),
) -> list[Telemetry]:
    query = select(Telemetry)
    if sensor_id is not None:
        query = query.where(Telemetry.sensor_id == sensor_id)
    if last_minutes is not None:
        query = query.where(
            Telemetry.measured_at >= datetime.now(UTC) - timedelta(minutes=last_minutes)
        )
    query = (
        query.order_by(desc(Telemetry.measured_at)).offset((page - 1) * page_size).limit(page_size)
    )
    return list(await db.scalars(query))


@router.get("/sensors/{sensor_id}/telemetry", response_model=list[TelemetryRead])
async def sensor_telemetry(
    sensor_id: int,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=100, ge=1, le=500),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles("Operator", "Engineer", "Admin")),
) -> list[Telemetry]:
    if await db.get(Sensor, sensor_id) is None:
        raise HTTPException(status_code=404, detail="Sensor not found")
    result = await db.scalars(
        select(Telemetry)
        .where(Telemetry.sensor_id == sensor_id)
        .order_by(desc(Telemetry.measured_at))
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return list(result)
