from functools import lru_cache
from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

TRACKER_DIR = Path(__file__).parent.parent
class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=TRACKER_DIR.parent / ".env",
        env_prefix="EXPENSE_",
        extra="ignore"
    )
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/expenses"
    secret_key: SecretStr

@lru_cache
def get_settings() -> Settings:
    return Settings()