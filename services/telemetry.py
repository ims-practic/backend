from datetime import UTC, datetime
from decimal import Decimal

from models.alerts import Alert
from models.sensors import Sensor
from models.telemetry import Telemetry
from models.types import AlertSeverity, AlertStatus, TelemetryQuality
from sqlalchemy.ext.asyncio import AsyncSession


def determine_quality(sensor: Sensor, value: Decimal) -> TelemetryQuality:
    if value < sensor.min_value or value > sensor.max_value:
        return TelemetryQuality.INVALID
    if abs(value) >= abs(sensor.critical_threshold):
        return TelemetryQuality.BAD
    if abs(value) >= abs(sensor.warning_threshold):
        return TelemetryQuality.WARNING
    return TelemetryQuality.GOOD


async def process_telemetry(
    db: AsyncSession,
    sensor: Sensor,
    value: Decimal,
    measured_at: datetime | None = None,
) -> tuple[Telemetry, Alert | None]:
    quality = determine_quality(sensor, value)
    telemetry = Telemetry(
        sensor_id=sensor.id,
        value=value,
        measured_at=measured_at or datetime.now(UTC),
        quality=quality,
    )
    db.add(telemetry)
    await db.flush()

    alert: Alert | None = None
    if quality in (TelemetryQuality.WARNING, TelemetryQuality.BAD):
        severity = (
            AlertSeverity.CRITICAL if quality == TelemetryQuality.BAD else AlertSeverity.WARNING
        )
        threshold = (
            "критический порог" if severity == AlertSeverity.CRITICAL else "порог предупреждения"
        )
        alert = Alert(
            severity=severity,
            status=AlertStatus.FIRING,
            message=f"Датчик «{sensor.name}» превысил {threshold}: {value:.2f} {sensor.unit.value}",
            triggered_at=datetime.now(UTC),
            sensor_id=sensor.id,
            telemetry_id=telemetry.id,
        )
        db.add(alert)
        await db.flush()
    return telemetry, alert
