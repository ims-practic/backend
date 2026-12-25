"""Демо-режим: сид демо-реестра, идемпотентность и закрытие зависших сессий эмуляции."""

from decimal import Decimal

import pytest
from models.emulation_sessions import EmulationSessions
from models.equipment import Equipment
from models.sensors import Sensor
from models.types import EmulationStatus
from services.demo_mode import reset_stale_sessions, seed_demo_data
from sqlalchemy import func, select


@pytest.mark.asyncio
async def test_seed_creates_registry_with_consistent_thresholds(session_factory):
    async with session_factory() as db:
        count = await seed_demo_data(db)
        assert count > 0
        assert await db.scalar(select(func.count()).select_from(Equipment)) == 6
        assert await db.scalar(select(func.count()).select_from(Sensor)) == count
        # Пороги согласованы с диапазоном датчика: min <= warn <= crit <= max (§6.9).  # noqa: RUF003
        for sensor in await db.scalars(select(Sensor)):
            assert (
                sensor.min_value
                <= sensor.warning_threshold
                <= sensor.critical_threshold
                <= sensor.max_value
            )


@pytest.mark.asyncio
async def test_seed_is_idempotent(session_factory):
    async with session_factory() as db:
        await seed_demo_data(db)
        assert await seed_demo_data(db) == 0
        assert await db.scalar(select(func.count()).select_from(Equipment)) == 6


@pytest.mark.asyncio
async def test_seed_does_not_touch_existing_registry(session_factory):
    async with session_factory() as db:
        db.add(
            Equipment(
                name="Собственное",
                equipment_type="Турбина",
                location="Зал",
                status=True,
                description=None,
            )
        )
        await db.commit()
    async with session_factory() as db:
        assert await seed_demo_data(db) == 0


@pytest.mark.asyncio
async def test_reset_stale_sessions_closes_running(session_factory):
    async with session_factory() as db:
        await seed_demo_data(db)
        sensor_id = await db.scalar(select(Sensor.id).limit(1))
        db.add(
            EmulationSessions(
                sensor_id=sensor_id, status=EmulationStatus.RUNNING, interval_ms=Decimal("5000")
            )
        )
        db.add(
            EmulationSessions(
                sensor_id=sensor_id, status=EmulationStatus.STOPPED, interval_ms=Decimal("5000")
            )
        )
        await db.commit()
    async with session_factory() as db:
        await reset_stale_sessions(db)
        statuses = list(
            await db.scalars(select(EmulationSessions.status).order_by(EmulationSessions.id))
        )
        assert statuses == [EmulationStatus.STOPPED, EmulationStatus.STOPPED]
