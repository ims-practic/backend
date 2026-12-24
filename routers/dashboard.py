from datetime import UTC, datetime, timedelta

from core.permissions import require_roles
from db.session import get_db
from fastapi import APIRouter, Depends
from models.alerts import Alert
from models.equipment import Equipment
from models.sensors import Sensor
from models.telemetry import Telemetry
from models.types import AlertStatus
from models.users import User
from schemas.telemetry import TelemetryRead
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("")
async def dashboard(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles("Operator", "Engineer", "Admin")),
) -> dict[str, object]:
    equipments = list(await db.scalars(select(Equipment)))
    alarm_ids: set[int] = set()
    warning_ids: set[int] = set()
    alerts = list(
        await db.scalars(
            select(Alert).where(Alert.status.in_([AlertStatus.FIRING, AlertStatus.ACKNOWLEDGED]))
        )
    )
    for alert in alerts:
        sensor = await db.get(Sensor, alert.sensor_id)
        if sensor is not None:
            if alert.severity.value == "critical":
                alarm_ids.add(sensor.equipment_id)
            else:
                warning_ids.add(sensor.equipment_id)

    latest: list[Telemetry] = []
    for sensor in await db.scalars(select(Sensor)):
        row = await db.scalar(
            select(Telemetry)
            .where(Telemetry.sensor_id == sensor.id)
            .order_by(Telemetry.measured_at.desc())
            .limit(1)
        )
        if row is not None:
            latest.append(row)

    return {
        "equipment": {
            "normal": sum(
                1
                for item in equipments
                if item.status and item.id not in alarm_ids and item.id not in warning_ids
            ),
            "warning": sum(1 for item in equipments if item.status and item.id in warning_ids),
            "alarm": sum(1 for item in equipments if item.status and item.id in alarm_ids),
            "inactive": sum(1 for item in equipments if not item.status),
        },
        "latest_telemetry": [TelemetryRead.model_validate(t) for t in latest],
        "active_alerts": len(alerts),
        "websocket_status": "available",
    }


@router.get("/telemetry/15m", response_model=list[TelemetryRead])
async def telemetry_last_15_minutes(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles("Operator", "Engineer", "Admin")),
) -> list[Telemetry]:
    cutoff = datetime.now(UTC) - timedelta(minutes=15)
    result = await db.scalars(
        select(Telemetry)
        .where(Telemetry.measured_at >= cutoff)
        .order_by(Telemetry.measured_at.desc())
    )
    return list(result)
