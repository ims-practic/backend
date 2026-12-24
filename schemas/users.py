from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator


class RoleRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: int
    name: str


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    full_name: str
    is_active: bool
    role: RoleRead
    created_at: datetime


class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    full_name: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=8, max_length=128)
    role_id: int
    is_active: bool = True


class UserUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=1, max_length=100)
    password: str | None = Field(default=None, min_length=8, max_length=128)
    role_id: int | None = None
    is_active: bool | None = None

    @model_validator(mode="before")
    @classmethod
    def reject_null_values(cls, values: object) -> object:
        if isinstance(values, dict) and any(value is None for value in values.values()):
            raise ValueError("Поля обновления пользователя не могут быть пустыми")
        return values
