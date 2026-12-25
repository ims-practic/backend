from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "IMS"
    # Секреты и URL БД не имеют значений по умолчанию: без них приложение не запустится.
    database_url: str
    jwt_secret: str = Field(min_length=32)
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    cors_origins: list[str] = ["http://localhost:5173"]
    admin_username: str = "admin"
    admin_password: str = Field(min_length=12)
    # DEMO=on: демо-стенд — сид демо-реестра при пустой БД и автостарт эмуляции включённых датчиков.
    demo: bool = False

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    # Обязательные поля заполняются из окружения при старте приложения
    return Settings()  # type: ignore[call-arg]
