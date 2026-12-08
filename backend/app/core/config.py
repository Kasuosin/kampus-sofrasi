"""Uygulama ayarları. Değerler ortam değişkenlerinden veya backend/.env dosyasından okunur."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/.env – komut hangi klasörden çalıştırılırsa çalıştırılsın aynı dosya okunur
BACKEND_ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BACKEND_ENV_FILE, env_file_encoding="utf-8", extra="ignore"
    )

    app_name: str = "Dinamik Yemek İsrafı ve Askıda Öğün Ağı"
    app_env: str = "development"  # development | test | production
    debug: bool = False

    database_url: str = Field(..., description="postgresql+psycopg://user:pass@host:port/db")
    # HS256 için en az 32 bayt önerilir
    secret_key: str = Field(..., min_length=32)

    cors_origins: str = "http://localhost:5173"

    # --- Kimlik doğrulama ---
    access_token_minutes: int = 15
    refresh_token_days: int = 7
    refresh_cookie_name: str = "yd_refresh"
    cookie_secure: bool = True  # yalnızca HTTP üzerinden geliştirmede false yapılır
    max_failed_logins: int = 5
    lockout_minutes: int = 15

    # --- Öğrenci doğrulama ---
    university_email_domain: str = "ogr.deu.edu.tr"
    verification_code_minutes: int = 10
    verification_max_attempts: int = 5
    verification_resend_seconds: int = 60
    verification_max_per_hour: int = 5

    # --- Kötüye kullanım önleme ---
    rate_limit_enabled: bool = True
    # Yalnızca güvenilir bir ters vekil sunucu arkasında true yapın (X-Forwarded-For)
    trust_proxy_headers: bool = False

    # --- Zamanlanmış işler (APScheduler) ---
    scheduler_enabled: bool = True
    scheduler_interval_seconds: int = Field(60, ge=10, le=600)

    # --- E-posta ---
    email_backend: str = "console"  # console | smtp
    email_from: str = "noreply@example.edu.tr"
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_starttls: bool = True

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @model_validator(mode="after")
    def _production_guards(self) -> "Settings":
        """Üretimde güvensiz ayarlarla açılmayı engeller."""
        if self.is_production:
            problems = []
            if self.debug:
                problems.append("DEBUG=true")
            if self.email_backend == "console":
                problems.append("EMAIL_BACKEND=console (kodlar loglara yazılır)")
            if not self.cookie_secure:
                problems.append("COOKIE_SECURE=false")
            if "change-me" in self.secret_key:
                problems.append("SECRET_KEY varsayılan değerde")
            if not self.rate_limit_enabled:
                problems.append("RATE_LIMIT_ENABLED=false")
            insecure = [o for o in self.cors_origin_list if not o.startswith("https://")]
            if insecure:
                problems.append("CORS_ORIGINS HTTPS olmayan adres içeriyor")
            if problems:
                raise ValueError("Üretim için güvensiz ayarlar: " + ", ".join(problems))
        if self.email_backend not in {"console", "smtp"}:
            raise ValueError("EMAIL_BACKEND 'console' veya 'smtp' olmalıdır")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
