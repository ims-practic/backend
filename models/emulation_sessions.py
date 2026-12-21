from __future__ import annotations

from decimal import Decimal
from typing import TYPE_CHECKING, datetime

from sqlalchemy import DateTime, Integer, Numeric, func
from sqlalchemy.orm import ForeignKey, Mapped, mapped_column, relationship
from sqlalchemy.orm import enum as SAEnum

from backend.models.base import Base
from backend.models.types import EmulationStatus

if TYPE_CHECKING:
    from backend.models.users import User


class EmulationSessions(Base):
    __tablename__ = "emulation_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    status: Mapped[EmulationStatus] = mapped_column(
        SAEnum(EmulationStatus), nullable=False, default=EmulationStatus.PENDING, index=True
    )

    interval_ms: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    stopped_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    started_by_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), index=True
    )
    started_by: Mapped[User | None] = relationship(back_populates=None)
