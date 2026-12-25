import asyncio
import random
from contextlib import suppress
from datetime import UTC
from decimal import Decimal

from db.session import SessionLocal
from models.emulation_sessions import EmulationSessions
from models.sensors import Sensor
from models.types import EmulationStatus, EventType
from services.event_logger import log_event
from services.telemetry import process_telemetry
from sqlalchemy import select
from websocket.manager import connection_manager


class EmulatorEngine:
    def __init__(self) -> None:
        self.tasks: dict[int, asyncio.Task[None]] = {}

    def is_running(self, sensor_id: int) -> bool:
        task = self.tasks.get(sensor_id)
        return task is not None and not task.done()

    async def start(
        self,
        sensor_id: int,
        user_id: int | None = None,
    ) -> EmulationSessions:
        if self.is_running(sensor_id):
            raise RuntimeError("Эмуляция для этого датчика уже запущена")

        async with SessionLocal() as db:
            sensor = await db.get(Sensor, sensor_id)
            if sensor is None:
                raise LookupError("Датчик не найден")
            if not sensor.is_enabled:
                raise RuntimeError("Датчик выключен")

            session = EmulationSessions(
                sensor_id=sensor.id,
                started_by_id=user_id,
                status=EmulationStatus.RUNNING,
                interval_ms=Decimal(str(sensor.sampling_interval * 1000)),
            )
            db.add(session)
            await db.flush()
            await log_event(
                db,
                EventType.EMULATION_STARTED,
                user_id=user_id,
                sensor_id=sensor.id,
                details={"session_id": session.id},
            )
            await db.commit()
            await db.refresh(session)

        task = asyncio.create_task(self._run(sensor_id, session.id))
        self.tasks[sensor_id] = task
        return session

    async def stop(self, sensor_id: int, user_id: int) -> EmulationSessions:
        task = self.tasks.pop(sensor_id, None)
        if task is not None:
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task

        async with SessionLocal() as db:
            session = await db.scalar(
                select(EmulationSessions)
                .where(
                    EmulationSessions.sensor_id == sensor_id,
                    EmulationSessions.status == EmulationStatus.RUNNING,
                )
                .order_by(EmulationSessions.id.desc())
            )
            if session is None:
                raise LookupError("Запущенная сессия эмуляции не найдена")
            from datetime import datetime

            session.status = EmulationStatus.STOPPED
            session.stopped_at = datetime.now(UTC)
            await log_event(
                db,
                EventType.EMULATION_STOPPED,
                user_id=user_id,
                sensor_id=sensor_id,
                details={"session_id": session.id},
            )
            await db.commit()
            await db.refresh(session)
            return session

    async def _run(self, sensor_id: int, session_id: int) -> None:
        iteration = 0
        try:
            while True:
                iteration += 1
                async with SessionLocal() as db:
                    sensor = await db.get(Sensor, sensor_id)
                    if sensor is None or not sensor.is_enabled:
                        break
                    midpoint = (sensor.min_value + sensor.max_value) / 2
                    deviation = (sensor.max_value - sensor.min_value) / 4
                    value = midpoint + Decimal(
                        str(random.uniform(-float(deviation), float(deviation)))
                    )
                    # ponytail: принудительная авария только на части датчиков (id % 4 == 0),
                    # иначе за пару минут весь реестр уходит в аварию и дашборд всегда показывает 0 нормы
                    if iteration % 20 == 0 and sensor.id % 4 == 0:
                        value = sensor.critical_threshold + Decimal("1")
                    telemetry, alert = await process_telemetry(db, sensor, value)
                    await log_event(
                        db,
                        EventType.TELEMETRY_RECEIVED,
                        sensor_id=sensor.id,
                        details={"telemetry_id": telemetry.id, "session_id": session_id},
                    )
                    if alert is not None:
                        # §10.2: обнаружение отклонения фиксируется в журнале событий
                        await log_event(
                            db,
                            EventType.ALERT_TRIGGERED,
                            equipment_id=sensor.equipment_id,
                            sensor_id=sensor.id,
                            details={
                                "alert_id": alert.id,
                                "severity": alert.severity.value,
                                "value": float(value),
                            },
                        )
                    await db.commit()

                    await connection_manager.broadcast(
                        {
                            "type": "telemetry.updated",
                            "data": {
                                "sensor_id": telemetry.sensor_id,
                                "value": float(telemetry.value),
                                "quality": telemetry.quality.value,
                                "measured_at": telemetry.measured_at.isoformat(),
                            },
                        }
                    )
                    if alert is not None:
                        await connection_manager.broadcast(
                            {
                                "type": "alert.created",
                                "data": {
                                    "alert_id": alert.id,
                                    "sensor_id": alert.sensor_id,
                                    "severity": alert.severity.value,
                                    "status": alert.status.value,
                                },
                            }
                        )
                await asyncio.sleep(float(sensor.sampling_interval))
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            async with SessionLocal() as db:
                session = await db.get(EmulationSessions, session_id)
                if session is not None:
                    session.status = EmulationStatus.FAILED
                    from datetime import datetime

                    session.stopped_at = datetime.now(UTC)
                    await log_event(
                        db,
                        EventType.EMULATION_FAILED,
                        sensor_id=sensor_id,
                        details={"session_id": session_id, "error": str(exc)},
                    )
                    await db.commit()


emulator_engine = EmulatorEngine()
