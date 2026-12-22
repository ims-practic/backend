from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, ForeignKey, Integer, String
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import Base
from models.types import SignalType, SignalUnit, numeric_5_2_not_null

if TYPE_CHECKING:
    from models.alerts import Alert
    from models.emulation_sessions import EmulationSessions
    from models.equipment import Equipment
    from models.telemetry import Telemetry


class Sensor(Base):
    __tablename__ = "sensors"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    equipment_id: Mapped[int] = mapped_column(
        ForeignKey("equipments.id", ondelete="CASCADE"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(50), nullable=False)
    signal_type: Mapped[SignalType] = mapped_column(SAEnum(SignalType), nullable=False)
    unit: Mapped[SignalUnit] = mapped_column(SAEnum(SignalUnit), nullable=False)
    min_value: Mapped[numeric_5_2_not_null]
    max_value: Mapped[numeric_5_2_not_null]
    warning_threshold: Mapped[numeric_5_2_not_null]
    critical_threshold: Mapped[numeric_5_2_not_null]
    sampling_interval: Mapped[int] = mapped_column(Integer, default=60)
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True)

    equipment: Mapped[Equipment] = relationship(back_populates="sensors")
    telemetry: Mapped[list[Telemetry]] = relationship(
        back_populates="sensor", cascade="all, delete-orphan"
    )
    alerts: Mapped[list[Alert]] = relationship(
        back_populates="sensor", cascade="all, delete-orphan"
    )
    emulation_sessions: Mapped[list[EmulationSessions]] = relationship(
        back_populates="sensor", cascade="all, delete-orphan"
    )
