from decimal import Decimal
from typing import Annotated

from models.types import SignalType, SignalUnit
from pydantic import BaseModel, ConfigDict, Field, model_validator

SensorDecimal = Annotated[Decimal, Field(max_digits=5, decimal_places=2)]


def sensor_range_error(
    min_value: Decimal,
    max_value: Decimal,
    warning_threshold: Decimal,
    critical_threshold: Decimal,
) -> str | None:
    if min_value >= max_value:
        return "Минимальное значение должно быть меньше максимального"
    if not min_value <= warning_threshold <= max_value:
        return "Порог предупреждения должен быть в диапазоне датчика"
    if not min_value <= critical_threshold <= max_value:
        return "Критический порог должен быть в диапазоне датчика"
    if abs(warning_threshold) >= abs(critical_threshold):
        return "Порог предупреждения должен быть меньше критического порога"
    return None


class SensorCreate(BaseModel):
    equipment_id: int
    name: str = Field(min_length=1, max_length=50)
    signal_type: SignalType
    unit: SignalUnit
    min_value: SensorDecimal
    max_value: SensorDecimal
    warning_threshold: SensorDecimal
    critical_threshold: SensorDecimal
    sampling_interval: int = Field(default=60, ge=1)
    is_enabled: bool = True

    @model_validator(mode="after")
    def validate_ranges(self) -> "SensorCreate":
        error = sensor_range_error(
            self.min_value,
            self.max_value,
            self.warning_threshold,
            self.critical_threshold,
        )
        if error is not None:
            raise ValueError(error)
        return self


class SensorUpdate(BaseModel):
    equipment_id: int | None = None
    name: str | None = Field(default=None, min_length=1, max_length=50)
    signal_type: SignalType | None = None
    unit: SignalUnit | None = None
    min_value: SensorDecimal | None = None
    max_value: SensorDecimal | None = None
    warning_threshold: SensorDecimal | None = None
    critical_threshold: SensorDecimal | None = None
    sampling_interval: int | None = Field(default=None, ge=1)
    is_enabled: bool | None = None

    @model_validator(mode="before")
    @classmethod
    def reject_null_values(cls, values: object) -> object:
        if isinstance(values, dict) and any(value is None for value in values.values()):
            raise ValueError("Поля обновления датчика не могут быть пустыми")
        return values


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
