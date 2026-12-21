from __future__ import annotations

from typing import TYPE_CHECKING
from datetime import datetime

from sqlalchemy import (
    Integer,
    ForeignKey,
    DateTime,
    Text,
    String,
    Index,
    func
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import enum as SAEnum

from backend.models.base import Base
from backend.models.types import (
    AlertSeverity,
    AlertStatus
)

if TYPE_CHECKING:
    from backend.models.user import User


class Alert(Base):
    __tablename__ = 'alerts'

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    severity: Mapped[AlertSeverity] = mapped_column(SAEnum(AlertSeverity), nullable=False)
    status: Mapped[AlertStatus] = mapped_column(SAEnum(AlertStatus), nullable=False, default=AlertStatus.TRIGGERED)
    message: Mapped[str] = mapped_column(Text)

    triggered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    acknowledged_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False) 
    resolved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    sensor_id: Mapped[int] = mapped_column(ForeignKey("sensors.id", ondelete="CASCADE"), nullable=False)
    telemetry_id: Mapped[int] = mapped_column(ForeignKey("telemetry.id", ondelete='CASCADE'), nullable=False)

    acknowledged_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete='SET NULL'), nullable=False)
    acknowledged_by: Mapped["User | None"] = relationship(back_populates="acknowledged_alerts")

    __table_args__ = (
        Index("ix_alerts_status_severity", "status", "severity"),
        Index("ix_alerts_triggered_at", "triggered_at"),
    )