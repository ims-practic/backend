from core.permissions import require_roles
from db.session import get_db
from fastapi import APIRouter, Depends, Query, status
from models.equipment import Equipment
from models.users import User
from schemas.equipment import EquipmentCreate, EquipmentRead, EquipmentUpdate
from services import equipment as equipment_service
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
    return await equipment_service.list_equipment(db, search, status_filter, page, page_size)


@router.post("", response_model=EquipmentRead, status_code=status.HTTP_201_CREATED)
async def create_equipment(
    payload: EquipmentCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles("Engineer", "Admin")),
) -> Equipment:
    return await equipment_service.create_equipment(db, payload, current_user.id)


@router.get("/{equipment_id}", response_model=EquipmentRead)
async def get_equipment(
    equipment_id: int,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles("Operator", "Engineer", "Admin")),
) -> Equipment:
    return await equipment_service.get_equipment(db, equipment_id)


@router.patch("/{equipment_id}", response_model=EquipmentRead)
async def update_equipment(
    equipment_id: int,
    payload: EquipmentUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles("Engineer", "Admin")),
) -> Equipment:
    return await equipment_service.update_equipment(db, equipment_id, payload, current_user.id)


@router.delete("/{equipment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def archive_equipment(
    equipment_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles("Admin")),
) -> None:
    await equipment_service.archive_equipment(db, equipment_id, current_user.id)
