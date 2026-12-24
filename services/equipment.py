"""Бизнес-логика оборудования: создание, обновление и архивирование."""

from fastapi import HTTPException, status
from models.equipment import Equipment
from models.types import EventType
from schemas.equipment import EquipmentCreate, EquipmentUpdate
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from services.event_logger import log_event


async def list_equipment(
    db: AsyncSession,
    search: str | None,
    status_filter: bool | None,
    page: int,
    page_size: int,
) -> list[Equipment]:
    query = select(Equipment)
    if search:
        pattern = f"%{search}%"
        query = query.where(Equipment.name.ilike(pattern) | Equipment.location.ilike(pattern))
    if status_filter is not None:
        query = query.where(Equipment.status == status_filter)
    query = query.order_by(Equipment.id).offset((page - 1) * page_size).limit(page_size)
    return list(await db.scalars(query))


async def create_equipment(db: AsyncSession, payload: EquipmentCreate, user_id: int) -> Equipment:
    if await db.scalar(select(Equipment).where(Equipment.name == payload.name)):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Наименование оборудования уже занято"
        )
    equipment = Equipment(**payload.model_dump())
    db.add(equipment)
    await db.flush()
    await log_event(
        db,
        EventType.EQUIPMENT_CREATED,
        user_id=user_id,
        equipment_id=equipment.id,
        details={"name": equipment.name},
    )
    await db.commit()
    await db.refresh(equipment)
    return equipment


async def get_equipment(db: AsyncSession, equipment_id: int) -> Equipment:
    equipment = await db.get(Equipment, equipment_id)
    if equipment is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Оборудование не найдено")
    return equipment


async def update_equipment(
    db: AsyncSession,
    equipment_id: int,
    payload: EquipmentUpdate,
    user_id: int,
) -> Equipment:
    equipment = await get_equipment(db, equipment_id)
    values = payload.model_dump(exclude_unset=True)
    new_name = values.get("name")
    if new_name is not None and new_name != equipment.name:
        duplicate = await db.scalar(
            select(Equipment).where(Equipment.name == new_name, Equipment.id != equipment.id)
        )
        if duplicate is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT, detail="Наименование оборудования уже занято"
            )
    for field, value in values.items():
        setattr(equipment, field, value)
    await log_event(
        db,
        EventType.EQUIPMENT_UPDATED,
        user_id=user_id,
        equipment_id=equipment.id,
        details={"changes": values},
    )
    await db.commit()
    await db.refresh(equipment)
    return equipment


async def archive_equipment(db: AsyncSession, equipment_id: int, user_id: int) -> None:
    # Мягкое архивирование: запись не удаляется физически, история сохраняется.
    equipment = await get_equipment(db, equipment_id)
    equipment.status = False
    await log_event(
        db,
        EventType.EQUIPMENT_DELETED,
        user_id=user_id,
        equipment_id=equipment.id,
        details={"action": "archived"},
    )
    await db.commit()
