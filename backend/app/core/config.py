import os
from dataclasses import dataclass, field


def _env(name: str, default: str | None = None) -> str | None:
    value = os.getenv(name)
    if value is None or value == "":
        return default
    return value


def _env_bool(name: str, default: bool) -> bool:
    value = _env(name)
    if value is None:
        return default
    return value.lower() in {"1", "true", "yes", "on"}


def _env_int(name: str, default: int) -> int:
    value = _env(name)
    return default if value is None else int(value)


def _env_list(name: str, default: tuple[str, ...]) -> tuple[str, ...]:
    value = _env(name)
    return default if value is None else tuple(item.strip() for item in value.split(",") if item.strip())

def _database_url() -> str:
    url = _env(
        "DATABASE_URL",
        "postgresql+psycopg://postgres:postgres@db:5432/pos_mvp",
    ) or ""

    if url.startswith("postgres://"):
        return url.replace("postgres://", "postgresql+psycopg://", 1)

    if url.startswith("postgresql://"):
        return url.replace("postgresql://", "postgresql+psycopg://", 1)

    return url

@dataclass(frozen=True)
class Settings:
    ENVIRONMENT: str = field(default_factory=lambda: _env("ENVIRONMENT", "development") or "development")
    DEBUG: bool = field(default_factory=lambda: _env_bool("DEBUG", True))
    SECRET_SALT: str = field(default_factory=lambda: _env("SECRET_SALT", "dev-secret-salt-change-me") or "")
    SECRET_KEY: str = field(default_factory=lambda: _env("SECRET_KEY", "dev-secret-key-change-me") or "")
    JWT_ALGORITHM: str = field(default_factory=lambda: _env("JWT_ALGORITHM", "HS256") or "HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = field(default_factory=lambda: _env_int("ACCESS_TOKEN_EXPIRE_MINUTES", 60))
    REFRESH_TOKEN_EXPIRE_DAYS: int = field(default_factory=lambda: _env_int("REFRESH_TOKEN_EXPIRE_DAYS", 7))
    DATABASE_URL: str = field(default_factory=_database_url)
    CORS_ORIGINS: tuple[str, ...] = field(default_factory=lambda: _env_list("CORS_ORIGINS", ("http://localhost:5173", "http://127.0.0.1:5173")))
    OBJECT_STORAGE_ENDPOINT_URL: str = field(default_factory=lambda: _env("OBJECT_STORAGE_ENDPOINT_URL", "http://seaweedfs:8333") or "")
    OBJECT_STORAGE_ACCESS_KEY_ID: str = field(default_factory=lambda: _env("OBJECT_STORAGE_ACCESS_KEY_ID", "pos-dev") or "")
    OBJECT_STORAGE_SECRET_ACCESS_KEY: str = field(default_factory=lambda: _env("OBJECT_STORAGE_SECRET_ACCESS_KEY", "pos-dev-secret") or "")
    OBJECT_STORAGE_BUCKET: str = field(default_factory=lambda: _env("OBJECT_STORAGE_BUCKET", "pos-dev-media") or "")
    OBJECT_STORAGE_REGION: str = field(default_factory=lambda: _env("OBJECT_STORAGE_REGION", "us-east-1") or "")
    OBJECT_STORAGE_PUBLIC_URL: str = field(default_factory=lambda: _env("OBJECT_STORAGE_PUBLIC_URL", "http://localhost:8333") or "")
    PRODUCTS_IMAGE_DIR: str = field(default_factory=lambda: _env("PRODUCTS_IMAGE_DIR", "products") or "")
    RESTAURANT_IMAGE_DIR: str = field(default_factory=lambda: _env("RESTAURANT_IMAGE_DIR", "restaurants") or "")
    
    def __post_init__(self) -> None:
        if self.ENVIRONMENT.lower() in {"production", "prod"}:
            if self.DEBUG:
                raise ValueError("DEBUG must be false in production")
            if len(self.SECRET_KEY) < 32 or self.SECRET_KEY == "dev-secret-key-change-me":
                raise ValueError("SECRET_KEY must be a unique value of at least 32 characters in production")


settings = Settings()
