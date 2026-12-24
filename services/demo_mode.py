"""Демо-режим (DEMO=on): сид демо-реестра оборудования и автостарт эмуляции.

Сид идемпотентен: выполняется только если реестр оборудования пуст.
Пороговые значения — условные демонстрационные (§2.2 технического задания), не эксплуатационные нормативы.
"""

from __future__ import annotations

import logging
from contextlib import suppress
from decimal import Decimal

from emulator.engine import emulator_engine
from models.emulation_sessions import EmulationSessions
from models.equipment import Equipment
from models.sensors import Sensor
from models.types import EmulationStatus, SignalType, SignalUnit
from models.users import User
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)

# (наименование, тип, локация, описание, [(имя датчика, сигнал, единица, min, max, warn, crit, интервал)])
DEMO_EQUIPMENT: list[
    tuple[str, str, str, str, list[tuple[str, SignalType, SignalUnit, int, int, int, int, int]]]
] = [
    (
        "Паровая турбина №1",
        "Турбина",
        "Машина зала, блок №1",
        "Демонстрационная паровая турбина.",
        [
            ("Температура пара", SignalType.TEMPERATURE, SignalUnit.CELSIUS, 300, 600, 550, 580, 5),
            (
                "Температура подшипников",
                SignalType.TEMPERATURE,
                SignalUnit.CELSIUS,
                20,
                90,
                70,
                85,
                5,
            ),
        ],
    ),
    (
        "Электрический генератор №1",
        "Генератор",
        "Машина зала, блок №1",
        "Демонстрационный генератор.",
        [
            ("Напряжение статора", SignalType.VOLTAGE, SignalUnit.VOLT, 198, 242, 235, 240, 5),
            ("Ток статора", SignalType.CURRENT, SignalUnit.AMPERE, 0, 800, 700, 780, 5),
            ("Частота сети", SignalType.FREQUENCY, SignalUnit.HERTZ, 49, 51, 50, 51, 5),
            ("Активная мощность", SignalType.POWER, SignalUnit.WATT, 0, 999, 850, 950, 5),
        ],
    ),
    (
        "Циркуляционный насос №1",
        "Насос",  # noqa: RUF001
        "Помещение воды, блок №1",
        "Демонстрационный циркуляционный насос.",
        [
            ("Давление на напоре", SignalType.PRESSURE, SignalUnit.PASCAL, 0, 500, 400, 450, 5),
            ("Ток двигателя", SignalType.CURRENT, SignalUnit.AMPERE, 0, 100, 85, 95, 5),
        ],
    ),
    (
        "Теплообменник №1",
        "Теплообменник",
        "Помещение воды, блок №1",
        "Демонстрационный теплообменник.",
        [
            (
                "Температура на выходе",
                SignalType.TEMPERATURE,
                SignalUnit.CELSIUS,
                40,
                90,
                80,
                88,
                5,
            ),
            ("Перепад давления", SignalType.PRESSURE, SignalUnit.PASCAL, 0, 100, 80, 95, 5),
        ],
    ),
    (
        "Система охлаждения №1",
        "Охлаждение",
        "Помещение воды, блок №2",
        "Демонстрационная система охлаждения.",
        [
            (
                "Температура теплоносителя",
                SignalType.TEMPERATURE,
                SignalUnit.CELSIUS,
                15,
                45,
                38,
                43,
                5,
            ),
            ("Давление в контуре", SignalType.PRESSURE, SignalUnit.PASCAL, 0, 300, 250, 280, 5),
        ],
    ),
    (
        "Парогенератор №1",
        "Парогенератор",
        "Машина зала, блок №2",
        "Демонстрационный парогенератор.",
        [
            ("Давление в баране", SignalType.PRESSURE, SignalUnit.PASCAL, 0, 999, 850, 950, 5),
            ("Температура воды", SignalType.TEMPERATURE, SignalUnit.CELSIUS, 200, 300, 280, 295, 5),
        ],
    ),
]


async def seed_demo_data(db: AsyncSession) -> int:
    """Создать демо-реестр, если оборудование ещё не зарегистрировано. Возвращает число датчиков."""
    if await db.scalar(select(Equipment.id).limit(1)) is not None:
        return 0

    sensor_count = 0
    for name, equipment_type, location, description, sensors in DEMO_EQUIPMENT:
        equipment = Equipment(
            name=name,
            equipment_type=equipment_type,
            location=location,
            status=True,
            description=description,
        )
        db.add(equipment)
        await db.flush()
        for sensor_name, signal_type, unit, min_value, max_value, warn, crit, interval in sensors:
            db.add(
                Sensor(
                    equipment_id=equipment.id,
                    name=sensor_name,
                    signal_type=signal_type,
                    unit=unit,
                    min_value=Decimal(min_value),
                    max_value=Decimal(max_value),
                    warning_threshold=Decimal(warn),
                    critical_threshold=Decimal(crit),
                    sampling_interval=interval,
                    is_enabled=True,
                )
            )
            sensor_count += 1
    await db.commit()
    logger.info("Демо-реестр создан: %s датчиков", sensor_count)
    return sensor_count


async def reset_stale_sessions(db: AsyncSession) -> None:
    """После перезапуска задачи эмуляции потеряны: зависшие сессии закрываем."""
    await db.execute(
        update(EmulationSessions)
        .where(EmulationSessions.status.in_([EmulationStatus.RUNNING, EmulationStatus.PENDING]))
        .values(status=EmulationStatus.STOPPED)
    )
    await db.commit()


async def start_demo_emulation(db: AsyncSession) -> int:
    """Запустить эмуляцию для всех включённых датчиков. Возвращает число запущенных сессий."""
    operator_id = await db.scalar(select(User.id).order_by(User.id).limit(1))
    sensor_ids = list(
        await db.scalars(select(Sensor.id).where(Sensor.is_enabled.is_(True)).order_by(Sensor.id))
    )
    started = 0
    for sensor_id in sensor_ids:
        with suppress(RuntimeError):
            await emulator_engine.start(sensor_id, operator_id)
            started += 1
    logger.info("Демо-режим: запущено сессий эмуляции: %s из %s", started, len(sensor_ids))
    return started
