from core.permissions import require_roles
from db.session import get_db
from emulator.engine import emulator_engine
from fastapi import APIRouter, Depends, HTTPException, Query, status
from models.equipment import Equipment
from models.sensors import Sensor
from models.types import EventType
from models.users import User
from schemas.sensors import SensorCreate, SensorRead, SensorUpdate
from services.event_logger import log_event
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter(prefix="/api", tags=["sensors"])


@router.get("/sensors", response_model=list[SensorRead])
async def list_sensors(
    equipment_id: int | None = None,
    enabled: bool | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles("Operator", "Engineer", "Admin")),
) -> list[Sensor]:
    query = select(Sensor)
    if equipment_id is not None:
        query = query.where(Sensor.equipment_id == equipment_id)
    if enabled is not None:
        query = query.where(Sensor.is_enabled == enabled)
    query = query.order_by(Sensor.id).offset((page - 1) * page_size).limit(page_size)
    return list(await db.scalars(query))


@router.post("/sensors", response_model=SensorRead, status_code=status.HTTP_201_CREATED)
async def create_sensor(
    payload: SensorCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles("Engineer", "Admin")),
) -> Sensor:
    if await db.get(Equipment, payload.equipment_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Equipment not found")
    sensor = Sensor(**payload.model_dump())
    db.add(sensor)
    await db.flush()
    await log_event(
        db,
        EventType.SENSOR_CREATED,
        user_id=current_user.id,
        equipment_id=sensor.equipment_id,
        sensor_id=sensor.id,
        details={"name": sensor.name},
    )
    await db.commit()
    await db.refresh(sensor)
    return sensor


@router.get("/sensors/{sensor_id}", response_model=SensorRead)
async def get_sensor(
    sensor_id: int,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles("Operator", "Engineer", "Admin")),
) -> Sensor:
    sensor = await db.get(Sensor, sensor_id)
    if sensor is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sensor not found")
    return sensor


@router.patch("/sensors/{sensor_id}", response_model=SensorRead)
async def update_sensor(
    sensor_id: int,
    payload: SensorUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles("Engineer", "Admin")),
) -> Sensor:
    sensor = await db.get(Sensor, sensor_id)
    if sensor is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sensor not found")
    values = payload.model_dump(exclude_unset=True)
    if "equipment_id" in values and await db.get(Equipment, values["equipment_id"]) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Equipment not found")
    merged = {
        "min_value": sensor.min_value,
        "max_value": sensor.max_value,
        "warning_threshold": sensor.warning_threshold,
        "critical_threshold": sensor.critical_threshold,
        **values,
    }
    if merged["min_value"] >= merged["max_value"]:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Invalid sensor range"
        )
    if not merged["min_value"] <= merged["warning_threshold"] <= merged["max_value"]:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Invalid warning threshold"
        )
    if not merged["min_value"] <= merged["critical_threshold"] <= merged["max_value"]:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Invalid critical threshold"
        )
    for field, value in values.items():
        setattr(sensor, field, value)
    await log_event(
        db,
        EventType.SENSOR_UPDATED,
        user_id=current_user.id,
        equipment_id=sensor.equipment_id,
        sensor_id=sensor.id,
        details={"changes": values},
    )
    await db.commit()
    await db.refresh(sensor)
    return sensor


@router.get("/equipment/{equipment_id}/sensors", response_model=list[SensorRead])
async def list_equipment_sensors(
    equipment_id: int,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles("Operator", "Engineer", "Admin")),
) -> list[Sensor]:
    if await db.get(Equipment, equipment_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Equipment not found")
    result = await db.scalars(
        select(Sensor).where(Sensor.equipment_id == equipment_id).order_by(Sensor.id)
    )
    return list(result)


@router.post("/sensors/{sensor_id}/start")
async def start_emulation(
    sensor_id: int,
    current_user: User = Depends(require_roles("Engineer", "Admin")),
) -> dict[str, object]:
    try:
        session = await emulator_engine.start(sensor_id, current_user.id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    return {"session_id": session.id, "status": session.status.value}


@router.post("/sensors/{sensor_id}/stop")
async def stop_emulation(
    sensor_id: int,
    current_user: User = Depends(require_roles("Engineer", "Admin")),
) -> dict[str, object]:
    try:
        session = await emulator_engine.stop(sensor_id, current_user.id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return {"session_id": session.id, "status": session.status.value}
