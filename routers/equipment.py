from core.permissions import require_roles
from db.session import get_db
from fastapi import APIRouter, Depends, HTTPException, Query, status
from models.equipment import Equipment
from models.types import EventType
from models.users import User
from schemas.equipment import EquipmentCreate, EquipmentRead, EquipmentUpdate
from services.event_logger import log_event
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter(prefix="/api/equipment", tags=["equipment"])


@router.get("", response_model=list[EquipmentRead])
async def list_equipment(
    search: str | None = None,
    status_filter: bool | None = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles("Operator", "Engineer", "Admin")),
) -> list[Equipment]:
    query = select(Equipment)
    if search:
        pattern = f"%{search}%"
        query = query.where(Equipment.name.ilike(pattern) | Equipment.location.ilike(pattern))
    if status_filter is not None:
        query = query.where(Equipment.status == status_filter)
    query = query.order_by(Equipment.id).offset((page - 1) * page_size).limit(page_size)
    return list(await db.scalars(query))


@router.post("", response_model=EquipmentRead, status_code=status.HTTP_201_CREATED)
async def create_equipment(
    payload: EquipmentCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles("Engineer", "Admin")),
) -> Equipment:
    if await db.scalar(select(Equipment).where(Equipment.name == payload.name)):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Equipment name already exists")
    equipment = Equipment(**payload.model_dump())
    db.add(equipment)
    await db.flush()
    await log_event(
        db,
        EventType.EQUIPMENT_CREATED,
        user_id=current_user.id,
        equipment_id=equipment.id,
        details={"name": equipment.name},
    )
    await db.commit()
    await db.refresh(equipment)
    return equipment


@router.get("/{equipment_id}", response_model=EquipmentRead)
async def get_equipment(
    equipment_id: int,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles("Operator", "Engineer", "Admin")),
) -> Equipment:
    equipment = await db.get(Equipment, equipment_id)
    if equipment is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Equipment not found")
    return equipment


@router.patch("/{equipment_id}", response_model=EquipmentRead)
async def update_equipment(
    equipment_id: int,
    payload: EquipmentUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles("Engineer", "Admin")),
) -> Equipment:
    equipment = await db.get(Equipment, equipment_id)
    if equipment is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Equipment not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(equipment, field, value)
    await log_event(
        db,
        EventType.EQUIPMENT_UPDATED,
        user_id=current_user.id,
        equipment_id=equipment.id,
        details={"changes": payload.model_dump(exclude_unset=True)},
    )
    await db.commit()
    await db.refresh(equipment)
    return equipment


@router.delete("/{equipment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def archive_equipment(
    equipment_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles("Admin")),
) -> None:
    equipment = await db.get(Equipment, equipment_id)
    if equipment is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Equipment not found")
    equipment.status = False
    await log_event(
        db,
        EventType.EQUIPMENT_DELETED,
        user_id=current_user.id,
        equipment_id=equipment.id,
        details={"action": "archived"},
    )
    await db.commit()
