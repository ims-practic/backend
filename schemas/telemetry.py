from datetime import datetime
from decimal import Decimal

from models.types import TelemetryQuality
from pydantic import BaseModel, ConfigDict, Field


class TelemetryCreate(BaseModel):
    sensor_id: int
    value: Decimal = Field(max_digits=10, decimal_places=3)
    measured_at: datetime | None = None


class TelemetryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    sensor_id: int
    value: Decimal
    measured_at: datetime
    quality: TelemetryQuality
