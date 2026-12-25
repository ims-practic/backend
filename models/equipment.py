from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, Integer, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import Base
from models.types import str_100_not_null

if TYPE_CHECKING:
    from models.sensors import Sensor


class Equipment(Base):
    __tablename__ = "equipments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str_100_not_null] = mapped_column(unique=True)
    equipment_type: Mapped[str_100_not_null]
    location: Mapped[str_100_not_null]
    status: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    sensors: Mapped[list[Sensor]] = relationship(
        back_populates="equipment",
        lazy="selectin",
        cascade="all, delete-orphan",
    )
