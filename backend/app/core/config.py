"""Uygulama ayarları. Değerler ortam değişkenlerinden veya backend/.env dosyasından okunur."""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Dinamik Yemek İsrafı ve Askıda Öğün Ağı"
    app_env: str = "development"
    debug: bool = False

    database_url: str = Field(..., description="postgresql+psycopg://user:pass@host:port/db")
    secret_key: str = Field(..., min_length=16)

    cors_origins: str = "http://localhost:5173"
    email_backend: str = "console"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
