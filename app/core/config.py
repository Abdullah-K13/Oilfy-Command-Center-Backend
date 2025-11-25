from pydantic_settings import BaseSettings
from pydantic import Field

class Settings(BaseSettings):
    APP_NAME: str = "Oilfy Analytics API"
    ENV: str = "dev"
    API_V1_STR: str = "/api"
    CORS_ORIGINS: str = "http://localhost:3000"

    # DB
    DATABASE_URL: str = Field(default="postgresql+asyncpg://postgres:postgres@db:5432/oilfy")
    SYNC_DATABASE_URL: str = Field(default="postgresql+psycopg2://postgres:postgres@db:5432/oilfy")

    # Security
    JWT_SECRET: str = "CHANGE_ME"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    class Config:
        env_file = ".env"
        extra = "ignore"

settings = Settings()
