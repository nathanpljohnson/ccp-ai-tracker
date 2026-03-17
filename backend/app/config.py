from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    db_path: str = "./data/db.sqlite"
    admin_api_key: str = "changeme-set-in-env"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.2"
    scrape_cron_hour: int = 3
    cors_origins: list[str] = ["*"]

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def database_url(self) -> str:
        return f"sqlite:///{self.db_path}"


@lru_cache
def get_settings() -> Settings:
    return Settings()
