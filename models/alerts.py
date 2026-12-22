from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Index, Integer, Text
from sqlalchemy import En as sa_enum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import Base
from models.types import AlertSeverity, AlertStatus

if TYPE_CHECKING:
    from models.user import User


class Alert(Base):
    __tablename__ = "alerts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    severity: Mapped[AlertSeverity] = mapped_column(sa_enum(AlertSeverity), nullable=False)
    status: Mapped[AlertStatus] = mapped_column(
        sa_enum(AlertStatus), nullable=False, default=AlertStatus.TRIGGERED
    )
    message: Mapped[str] = mapped_column(Text)

    triggered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server-default=func.now())
    acknowledged_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server-default=func.now())
    resolved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server-default=func.now())

    sensor_id: Mapped[int] = mapped_column(
        ForeignKey("sensors.id", ondelete="CASCADE"), nullable=False
    )
    telemetry_id: Mapped[int] = mapped_column(
        ForeignKey("telemetry.id", ondelete="CASCADE"), nullable=False
    )

    acknowledged_by_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=False
    )
    acknowledged_by: Mapped[User | None] = relationship(back_populates="acknowledged_alerts")

    __table_args__ = (
        Index("ix_alerts_status_severity", "status", "severity"),
        Index("ix_alerts_triggered_at", "triggered_at"),
    )
