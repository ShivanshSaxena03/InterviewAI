import os
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional

class Settings(BaseSettings):
    # App Settings
    PROJECT_NAME: str = "InterviewAI Backend"
    API_V1_STR: str = "/api/v1"
    BACKEND_URL: str = "http://localhost:8000"

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/interviewai"

    # JWT Security
    JWT_SECRET: str = "supersecretjwtkeyforinterviewaiservice123!"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    ALGORITHM: str = "HS256"

    # AI Services
    OPENAI_API_KEY: str = "mock-key"
    HUGGINGFACE_TOKEN: Optional[str] = None

    # AWS S3 Storage
    AWS_ACCESS_KEY_ID: str = "minioadmin"
    AWS_SECRET_ACCESS_KEY: str = "minioadmin"
    AWS_S3_BUCKET: str = "interview-reports"
    AWS_S3_ENDPOINT: Optional[str] = "http://localhost:9000"
    AWS_DEFAULT_REGION: str = "us-east-1"

    # SMTP Settings
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USER: str = "mock-email@gmail.com"
    SMTP_PASSWORD: str = "mock-password"
    SMTP_FROM_EMAIL: str = "no-reply@interviewai.com"

    model_config = SettingsConfigDict(
        env_file=os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env"),
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()
