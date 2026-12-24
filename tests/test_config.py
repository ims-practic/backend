import pytest
from core.config import Settings
from pydantic import ValidationError


@pytest.mark.parametrize(
    ("jwt_secret", "admin_password"),
    [
        ("short", "valid-admin-password"),
        ("a" * 32, "short"),
    ],
)
def test_settings_reject_weak_authentication_secrets(
    jwt_secret: str,
    admin_password: str,
) -> None:
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            jwt_secret=jwt_secret,
            admin_password=admin_password,
        )


def test_settings_require_authentication_secrets() -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, jwt_secret="", admin_password="")
