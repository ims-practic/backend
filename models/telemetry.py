from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    Integer,
    Text,
    DateTime,
    ForeignKey,
    Numeric,
    Index, 
    func
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import Enum

from backend.models.base import Base
from backend.models.types import TelemetryQuality


class Telemetry(Base):
    __tablename__ = 'telemetry'
    __table_args__ = (
        Index("ix_telemetry_sensor_time", "sensor_id", "measured_at"),
    )


    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    sensor_id: Mapped[int] = mapped_column(
        ForeignKey("sensors.id", ondelete='CASCADE'),
        nullable=False
    )
    value: Mapped[Decimal] = mapped_column(Numeric(10, 3), nullable=False)
    measured_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )
    quality: Mapped[TelemetryQuality] = mapped_column(Enum(TelemetryQuality), default=TelemetryQuality.GOOD)

    sensor: Mapped[Sensor] = relationship(back_populates='telemetry')
