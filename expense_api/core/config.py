from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

TRACKER_DIR = Path(__file__).parent.parent
class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="EXPENSE_",
        extra="ignore"
    )
    database_url: str = f"sqlite:///{TRACKER_DIR}/expenses.db"

@lru_cache
def get_settings() -> Settings:
    return Settings()