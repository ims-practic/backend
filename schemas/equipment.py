from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator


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

    @model_validator(mode="before")
    @classmethod
    def reject_null_required_fields(cls, values: object) -> object:
        required_fields = ("name", "equipment_type", "location", "status")
        if isinstance(values, dict) and any(
            field in values and values[field] is None for field in required_fields
        ):
            raise ValueError("Поля оборудования не могут быть пустыми")
        return values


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
