from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BASE_DIR / ".env", env_file_encoding="utf-8")

    project_name: str = "Pocket Task Manager"
    version: str = "0.0.0"
    host: str = "127.0.0.1"
    port: int = 8000
    debug: bool = False


SETTINGS = Settings()
