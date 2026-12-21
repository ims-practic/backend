from __future__ import annotations

from sqlalchemy import (
    Integer,
    String,
    ForeignKey,
    Enum as SAEnum,
    func,
    Boolean
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.models.base import Base
from backend.models.types import numeric_5_2_not_null, SignalUnit


class Sensor(Base):
    __tablename__ = "sensors"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    equipment_id: Mapped[int] = mapped_column(
        ForeignKey("equipments.id", ondelete="CASCADE"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(50), nullable=False)
    signal_type_unit: Mapped[SignalUnit | None] = mapped_column(SAEnum(SignalUnit))
    min_value: Mapped[numeric_5_2_not_null]
    max_value: Mapped[numeric_5_2_not_null]
    warning_threshold: Mapped[numeric_5_2_not_null]
    critical_threshold: Mapped[numeric_5_2_not_null]
    sampling_interval: Mapped[int] = mapped_column(Integer, default=60)
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True)

    equipment: Mapped[Equipment] = relationship(back_populates="sensors")
    telemetry: Mapped[list[Telemetry]] = relationship(
        back_populates='sensor',
        cascade='all, delete-orphan'
    )
