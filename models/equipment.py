from datetime import datetime

from sqlalchemy import Integer, String, DateTime, Boolean, func, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.models.base import Base


class Equipment(Base):
    __tablename__ = 'equipments'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    equipment_type: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    location: Mapped[str] = mapped_column(String(30), nullable=False, unique=True)
    status: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    update_at:  Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())
