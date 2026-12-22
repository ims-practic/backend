from datetime import datetime
from typing import Any

from models.types import EventType
from pydantic import BaseModel, ConfigDict


class EventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    event_type: EventType
    details: dict[str, Any] | None
    created_at: datetime
    user_id: int | None
    equipment_id: int | None
    sensor_id: int | None
