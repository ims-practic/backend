from datetime import datetime

from sqlalchemy import Integer, String, Text, DateTime, Boolean, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.models.base import Base
from backend.models.types import str_100_not_null


class Equipment(Base):
    __tablename__ = "equipments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str_100_not_null] = mapped_column(unique=True)
    equipment_type: Mapped[str_100_not_null]
    location: Mapped[str_100_not_null]
    status: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )

    sensors: Mapped[list["Sensor"]] = relationship(
        back_populates="equipment",
        lazy="selectin",
        cascade="all, delete-orphan",
    )
