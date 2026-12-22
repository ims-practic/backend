from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class EquipmentCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    equipment_type: str = Field(min_length=1, max_length=100)
    location: str = Field(min_length=1, max_length=100)
    status: bool = True
    description: str | None = None


class EquipmentUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    equipment_type: str | None = Field(default=None, min_length=1, max_length=100)
    location: str | None = Field(default=None, min_length=1, max_length=100)
    status: bool | None = None
    description: str | None = None


class EquipmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    equipment_type: str
    location: str
    status: bool
    description: str | None
    created_at: datetime
    updated_at: datetime
