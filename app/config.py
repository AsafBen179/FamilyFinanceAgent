"""Application configuration loaded from environment variables."""
from pydantic_settings import BaseSettings
from functools import lru_cache
import os


class Settings(BaseSettings):
    # Database
    database_path: str = "./data/family_finance.db"

    # WhatsApp API
    whatsapp_api_url: str = "http://localhost:3000"
    whatsapp_api_key: str = ""

    # LLM Provider: "openrouter" or "local"
    llm_provider: str = "openrouter"
    llm_api_key: str = ""
    llm_model: str = "anthropic/claude-3.5-sonnet"

    # Provider-specific base URLs
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    local_base_url: str = "http://localhost:11434/v1"

    class Config:
        env_file = ".env"
        extra = "ignore"

    @property
    def database_url(self) -> str:
        db_path = os.path.abspath(self.database_path)
        return f"sqlite+aiosqlite:///{db_path}"

    @property
    def llm_base_url(self) -> str:
        if self.llm_provider == "local":
            return self.local_base_url
        return self.openrouter_base_url


@lru_cache()
def get_settings() -> Settings:
    return Settings()
