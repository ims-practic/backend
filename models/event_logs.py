from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, DateTime, ForeignKey, Index, func
from sqlalchemy import Enum as SAEnum
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import Base
from models.types import EventType

if TYPE_CHECKING:
    from models.equipment import Equipment
    from models.sensors import Sensor
    from models.users import User


class EventLog(Base):
    __tablename__ = "event_logs"
    __table_args__ = (Index("ix_event_logs_type_created", "event_type", "created_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    event_type: Mapped[EventType] = mapped_column(SAEnum(EventType), index=True)
    details: Mapped[dict[str, Any] | None] = mapped_column(
        JSON().with_variant(JSONB, "postgresql")
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), index=True
    )
    equipment_id: Mapped[int | None] = mapped_column(
        ForeignKey("equipments.id", ondelete="SET NULL"), index=True
    )
    sensor_id: Mapped[int | None] = mapped_column(
        ForeignKey("sensors.id", ondelete="SET NULL"), index=True
    )

    user: Mapped[User | None] = relationship()
    equipment: Mapped[Equipment | None] = relationship()
    sensor: Mapped[Sensor | None] = relationship()
