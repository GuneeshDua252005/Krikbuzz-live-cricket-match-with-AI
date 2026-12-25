"""Centralized environment configuration."""

from dataclasses import dataclass
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    app_env: str = os.getenv("APP_ENV", "development")
    jwt_secret: str = os.getenv("JWT_SECRET", "local-only-change-this-secret-before-deploy")
    jwt_expire_minutes: int = int(os.getenv("JWT_EXPIRE_MINUTES", "10080"))
    database_path: str = os.getenv("DATABASE_PATH", "./krikbuzz.db")
    cors_origins: tuple[str, ...] = tuple(
        item.strip()
        for item in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")
        if item.strip()
    )
    admin_email: str = os.getenv("ADMIN_EMAIL", "admin@krikbuzz.local").lower()
    admin_password: str = os.getenv("ADMIN_PASSWORD", "ChangeMe-Admin-123!")
    admin_name: str = os.getenv("ADMIN_NAME", "Krikbuzz Admin")
    llm_base_url: str = os.getenv(
        "LLM_BASE_URL", "https://api.groq.com/openai/v1"
    ).rstrip("/")
    llm_api_key: str = os.getenv("LLM_API_KEY", "")
    llm_model: str = os.getenv("LLM_MODEL", "your-provider-model-id")
    llm_timeout_seconds: float = float(os.getenv("LLM_TIMEOUT_SECONDS", "8"))
    simulator_interval_seconds: float = float(
        os.getenv("SIMULATOR_INTERVAL_SECONDS", "2.5")
    )
    simulator_max_overs: int = int(os.getenv("SIMULATOR_MAX_OVERS", "20"))

    @property
    def database_file(self) -> Path:
        return Path(self.database_path).expanduser().resolve()


settings = Settings()
