from decimal import Decimal

import pytest
from pydantic import ValidationError
from schemas.equipment import EquipmentUpdate
from schemas.sensors import SensorCreate, SensorUpdate, sensor_range_error
from schemas.users import UserUpdate


def test_sensor_create_rejects_values_outside_database_precision() -> None:
    with pytest.raises(ValidationError):
        SensorCreate(
            equipment_id=1,
            name="Temperature",
            signal_type="temperature",
            unit="C",
            min_value="-1000.00",
            max_value="100.00",
            warning_threshold="50.00",
            critical_threshold="80.00",
        )


def test_sensor_update_rejects_explicit_null_values() -> None:
    with pytest.raises(ValidationError):
        SensorUpdate(name=None)


def test_equipment_update_rejects_null_required_fields_but_allows_clearing_description() -> None:
    with pytest.raises(ValidationError):
        EquipmentUpdate(name=None)

    assert EquipmentUpdate(description=None).description is None


def test_user_update_rejects_explicit_null_values() -> None:
    with pytest.raises(ValidationError):
        UserUpdate(is_active=None)


def test_sensor_range_validation_rejects_reversed_thresholds() -> None:
    error = sensor_range_error(
        Decimal("-100.00"),
        Decimal("100.00"),
        Decimal("80.00"),
        Decimal("70.00"),
    )

    assert error == "Порог предупреждения должен быть меньше критического порога"


def test_sensor_range_validation_accepts_valid_thresholds() -> None:
    error = sensor_range_error(
        Decimal("-100.00"),
        Decimal("100.00"),
        Decimal("50.00"),
        Decimal("80.00"),
    )

    assert error is None
