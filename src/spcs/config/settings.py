"""Application configuration loaded from environment variables."""

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings for database and document root paths."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = Field(alias="DATABASE_URL")
    data_root: Path = Field(alias="DATA_ROOT")

    @property
    def data_root_path(self) -> Path:
        return Path(self.data_root)
