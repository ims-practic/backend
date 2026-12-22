from decimal import Decimal
import enum
from typing import Annotated

from sqlalchemy import Numeric, String
from sqlalchemy.orm import mapped_column

str_100_not_null = Annotated[str, mapped_column(String(100), nullable=False)]
numeric_5_2_not_null = Annotated[Decimal, mapped_column(Numeric(5, 2), nullable=False)]


class SignalUnit(enum.Enum):
    CELSIUS = "C"
    VOLT = "V"
    AMPERE = "A"
    WATT = "W"
    HERTZ = "Hz"
    PASCAL = "Pa"


class TelemetryQuality(enum.Enum):
    GOOD = "good"
    WARNING = "warning"
    BAD = "bad"
    INVALID = "invalid"


class AlertSeverity(enum.Enum):
    INFO = "info"
    LOW = "low"

    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class AlertStatus(enum.Enum):
    TRIGGERED = "triggered"
    ACKNOWLEDGED = "acknowledged"
    RESOLVED = "resolved"
    FALSE_POSITIVE = "false_positive"


class EventType(enum.Enum):
    USER_LOGIN_SUCCESS = "user_login_success"
    USER_LOGIN_FAILURE = "user_login_failure"
    PASSWORD_CHANGE = "password_change"

    ORDER_CREATED = "order_created"
    ORDER_CANCELLED = "order_cancelled"
    PAYMENT_COMPLETED = "payment_completed"

    JOB_STARTED = "job_started"
    JOB_FAILED = "job_failed"
    CACHE_INVALIDATED = "cache_invalidated"

    API_REQUEST_SENT = "api_request_sent"
    WEBHOOK_RECEIVED = "webhook_received"

    ALERT_TRIGGERED = "alert_triggered"
    METRIC_THRESHOLD_EXCEEDED = "metric_threshold_exceeded"

    EXCEPTION_CAUGHT = "exception_caught"
    RATE_LIMIT_EXCEEDED = "rate_limit_exceeded"


class EmulationStatus(enum.Enum):
    PENDING = "pending"  # сессия создана, но еще не запущена движком
    RUNNING = "running"  # эмуляция идет
    PAUSED = "paused"  # на паузе
    STOPPED = "stopped"  # остановлена пользователем
    COMPLETED = "completed"  # завершилась по таймеру/условию
    FAILED = "failed"  # упала с ошибкой
    CANCELLED = "cancelled"  # отменена администратором
