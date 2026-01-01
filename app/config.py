from pydantic_settings import BaseSettings
from functools import lru_cache
import os


class Settings(BaseSettings):
    database_path: str = "./data/family_finance.db"
    whatsapp_api_url: str = "http://localhost:3000"
    whatsapp_api_key: str = ""
    gemini_api_key: str = ""

    class Config:
        env_file = ".env"
        extra = "ignore"

    @property
    def database_url(self) -> str:
        db_path = os.path.abspath(self.database_path)
        return f"sqlite+aiosqlite:///{db_path}"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
