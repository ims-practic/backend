from decimal import Decimal

from models.types import SignalType, SignalUnit
from pydantic import BaseModel, ConfigDict, Field, model_validator


class SensorCreate(BaseModel):
    equipment_id: int
    name: str = Field(min_length=1, max_length=50)
    signal_type: SignalType
    unit: SignalUnit
    min_value: Decimal
    max_value: Decimal
    warning_threshold: Decimal
    critical_threshold: Decimal
    sampling_interval: int = Field(default=60, ge=1)
    is_enabled: bool = True

    @model_validator(mode="after")
    def validate_ranges(self) -> "SensorCreate":
        if self.min_value >= self.max_value:
            raise ValueError("min_value must be less than max_value")
        if not self.min_value <= self.warning_threshold <= self.max_value:
            raise ValueError("warning_threshold must be within sensor range")
        if not self.min_value <= self.critical_threshold <= self.max_value:
            raise ValueError("critical_threshold must be within sensor range")
        if abs(self.warning_threshold) >= abs(self.critical_threshold):
            raise ValueError("warning_threshold must be lower than critical_threshold")
        return self


class SensorUpdate(BaseModel):
    equipment_id: int | None = None
    name: str | None = Field(default=None, min_length=1, max_length=50)
    signal_type: SignalType | None = None
    unit: SignalUnit | None = None
    min_value: Decimal | None = None
    max_value: Decimal | None = None
    warning_threshold: Decimal | None = None
    critical_threshold: Decimal | None = None
    sampling_interval: int | None = Field(default=None, ge=1)
    is_enabled: bool | None = None


class SensorRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    equipment_id: int
    name: str
    signal_type: SignalType
    unit: SignalUnit
    min_value: Decimal
    max_value: Decimal
    warning_threshold: Decimal
    critical_threshold: Decimal
    sampling_interval: int
    is_enabled: bool
