from decimal import Decimal
from enum import Enum
from typing import Annotated

from sqlalchemy import String, Numeric
from sqlalchemy.orm import mapped_column


str_100_not_null = Annotated[str, mapped_column(String(100), nullable=False)]
numeric_5_2_not_null = Annotated[Decimal, mapped_column(Numeric(5, 2), nullable=False)]


class SignalUnit(str, Enum):
    CELSIUS = "C"
    VOLT = "V"
    AMPERE = "A"
    WATT = "W"
    HERTZ = "Hz"
    PASCAL = "Pa"


class TelemetryQuality(str, Enum):
    GOOD = 'good'
    WARNING = 'warning'
    BAD = 'bad'
    INVALID = 'invalid'
