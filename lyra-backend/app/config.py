from pydantic_settings import BaseSettings
from pydantic import Field
from typing import Optional
import os


class Settings(BaseSettings):
    # API Keys
    openai_api_key: Optional[str] = Field(None, env="OPENAI_API_KEY")
    anthropic_api_key: Optional[str] = Field(None, env="ANTHROPIC_API_KEY")
    google_api_key: Optional[str] = Field(None, env="GOOGLE_API_KEY")
    tavily_api_key: Optional[str] = Field(None, env="TAVILY_API_KEY")
    serper_api_key: Optional[str] = Field(None, env="SERPER_API_KEY")

    # App
    app_secret_key: str = Field("dev-secret-key", env="APP_SECRET_KEY")
    cors_origins: str = Field("http://localhost:3000,http://localhost:5173", env="CORS_ORIGINS")

    # Database
    database_url: str = Field("sqlite+aiosqlite:///./data/lyra.db", env="DATABASE_URL")
    vector_db_path: str = Field("./data/databases", env="VECTOR_DB_PATH")

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",")]

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
