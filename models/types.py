from decimal import Decimal
from enum import StrEnum
from typing import Annotated

from sqlalchemy import Numeric, String
from sqlalchemy.orm import mapped_column

str_100_not_null = Annotated[str, mapped_column(String(100), nullable=False)]
numeric_5_2_not_null = Annotated[Decimal, mapped_column(Numeric(5, 2), nullable=False)]


class SignalUnit(StrEnum):
    CELSIUS = "C"
    VOLT = "V"
    AMPERE = "A"
    WATT = "W"
    HERTZ = "Hz"
    PASCAL = "Pa"


class TelemetryQuality(StrEnum):
    GOOD = "good"
    WARNING = "warning"
    BAD = "bad"
    INVALID = "invalid"

class AlertSeverity(StrEnum):
    INFO = "info"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class AlertStatus(StrEnum):
    TRIGGERED = "triggered"
    ACKNOWLEDGED = "acknowledged"
    RESOLVED = "resolved"
    FALSE_POSITIVE = "false_positive"