"""Application configuration using Pydantic BaseSettings."""

from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # App
    APP_ENV: str = Field(default="development")
    APP_VERSION: str = Field(default="1.0.0")
    LOG_LEVEL: str = Field(default="INFO")

    # Database
    DATABASE_URL: str = Field(
        default="postgresql+asyncpg://educai:password@localhost:5432/educai"
    )
    # Synchronous URL for Alembic / Celery workers
    DATABASE_URL_SYNC: str = Field(
        default="postgresql://educai:password@localhost:5432/educai"
    )

    # Redis
    REDIS_URL: str = Field(default="redis://localhost:6379/0")

    # JWT
    JWT_SECRET: str = Field(default="change-me-to-random-256-bit-key")
    JWT_ALGORITHM: str = Field(default="HS256")
    JWT_EXPIRATION_HOURS: int = Field(default=24)

    # Auth flow
    ALLOW_PUBLIC_SIGNUP: bool = Field(default=False)

    # Ollama
    OLLAMA_BASE_URL: str = Field(default="http://localhost:11434")
    OLLAMA_MODEL: str = Field(default="qwen3.5:9b")
    OLLAMA_TIMEOUT: int = Field(default=120)
    OLLAMA_TEMPERATURE: float = Field(default=0.2)

    # Storage
    STORAGE_PATH: str = Field(default="./storage")

    # CORS
    CORS_ORIGINS: str = Field(default="http://localhost:3000")

    # Rate limiting
    RATE_LIMIT_PER_MINUTE: int = Field(default=100)
    UPLOAD_RATE_LIMIT_PER_HOUR: int = Field(default=10)

    # File upload
    MAX_FILE_SIZE_MB: int = Field(default=10)
    MAX_STUDENTS_PER_CSV: int = Field(default=200)

    model_config = {"env_file": ".env", "extra": "ignore"}


settings = Settings()
