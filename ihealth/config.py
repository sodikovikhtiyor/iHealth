"""Application configuration via pydantic-settings."""
import os
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
    )

    # Anthropic - read directly from ANTHROPIC_API_KEY
    anthropic_api_key: str = Field(default="", alias="ANTHROPIC_API_KEY")

    # iHealth-specific settings (IHEALTH_ prefix handled manually)
    model: str = Field(default="claude-sonnet-4-6", alias="IHEALTH_MODEL")
    data_dir: Path = Field(default=Path("./data"), alias="IHEALTH_DATA_DIR")
    api_host: str = Field(default="127.0.0.1", alias="IHEALTH_API_HOST")
    api_port: int = Field(default=8000, alias="IHEALTH_API_PORT")
    telegram_bot_token: str = Field(default="", alias="IHEALTH_TELEGRAM_BOT_TOKEN")

    @property
    def db_path(self) -> Path:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        return self.data_dir / "ihealth.db"


settings = Settings()
