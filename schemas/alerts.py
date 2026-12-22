from datetime import datetime

from models.types import AlertSeverity, AlertStatus
from pydantic import BaseModel, ConfigDict


class AlertRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    sensor_id: int
    telemetry_id: int
    severity: AlertSeverity
    status: AlertStatus
    message: str
    triggered_at: datetime
    acknowledged_at: datetime | None
    resolved_at: datetime | None
    acknowledged_by_id: int | None
