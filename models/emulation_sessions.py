from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Integer, Numeric, func
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import Base
from models.types import EmulationStatus

if TYPE_CHECKING:
    from models.sensors import Sensor
    from models.users import User


class EmulationSessions(Base):
    __tablename__ = "emulation_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    status: Mapped[EmulationStatus] = mapped_column(
        SAEnum(EmulationStatus), nullable=False, default=EmulationStatus.PENDING, index=True
    )

    interval_ms: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    stopped_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    sensor_id: Mapped[int] = mapped_column(
        ForeignKey("sensors.id", ondelete="CASCADE"), nullable=False, index=True
    )
    started_by_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), index=True
    )
    started_by: Mapped[User | None] = relationship()
    sensor: Mapped[Sensor] = relationship(back_populates="emulation_sessions")
