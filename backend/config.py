import os
from typing import List, Optional, Union
from pydantic import AnyHttpUrl, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


_IS_SERVERLESS = bool(os.getenv("VERCEL") or os.getenv("VERCEL_ENV") or os.getenv("SERVERLESS_MODE", "").lower() == "true")
_DEFAULT_DB_URL = "sqlite:////tmp/riskmanager.db" if _IS_SERVERLESS else "sqlite:///./riskmanager.db"
_DEFAULT_ASYNC_DB_URL = "sqlite+aiosqlite:////tmp/riskmanager.db" if _IS_SERVERLESS else "sqlite+aiosqlite:///./riskmanager.db"
_DEFAULT_CHROMA_DIR = "/tmp/chroma_db" if _IS_SERVERLESS else "./chroma_db"


class Settings(BaseSettings):
    PROJECT_NAME: str = "Autonomous AI Risk Manager"
    VERSION: str = "1.2.0"
    API_V1_STR: str = "/api/v1"
    ENVIRONMENT: str = "production" if _IS_SERVERLESS else "development"
    DEBUG: bool = not _IS_SERVERLESS

    # Auth & JWT
    SECRET_KEY: str = "riskmanager-enterprise-super-secret-jwt-key-for-local-development"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 1 day

    # Database
    DATABASE_URL: str = _DEFAULT_DB_URL
    DATABASE_URL_UNPOOLED: Optional[str] = None
    ASYNC_DATABASE_URL: str = _DEFAULT_ASYNC_DB_URL

    @field_validator("DATABASE_URL", "DATABASE_URL_UNPOOLED", mode="before")
    @classmethod
    def normalize_database_url(cls, v: Optional[str]) -> Optional[str]:
        """Normalize cloud DB URLs (quotes, postgres://, postgresql+psycopg://) for SQLAlchemy + psycopg2."""
        if not isinstance(v, str):
            return v
        cleaned = v.strip().strip('"').strip("'")
        if cleaned.startswith("postgres://"):
            cleaned = cleaned.replace("postgres://", "postgresql://", 1)
        elif cleaned.startswith("postgresql+psycopg://"):
            cleaned = cleaned.replace("postgresql+psycopg://", "postgresql://", 1)
        return cleaned

    # CORS
    BACKEND_CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://localhost:8000",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:8000",
        "*"
    ]

    # Primary LLM Engine: NVIDIA NIM API
    NVIDIA_API_KEY: str = os.getenv("NVIDIA_API_KEY", "")
    NVIDIA_BASE_URL: str = os.getenv("NVIDIA_BASE_URL", "https://integrate.api.nvidia.com/v1")
    NVIDIA_MODEL: str = os.getenv("NVIDIA_MODEL", "nvidia/nemotron-3-ultra-550b-a55b")

    # Secondary LLM Engine: Groq Fallback
    GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "")
    GROQ_BASE_URL: str = os.getenv("GROQ_BASE_URL", "https://api.groq.com/openai/v1")
    GROQ_MODEL: str = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")

    # Multi-LLM Orchestration Settings
    PRIMARY_LLM_PROVIDER: str = os.getenv("PRIMARY_LLM_PROVIDER", "nvidia")  # "nvidia" | "groq"
    LLM_TIMEOUT_SECONDS: int = int(os.getenv("LLM_TIMEOUT_SECONDS", "15"))
    LLM_MAX_RETRIES: int = int(os.getenv("LLM_MAX_RETRIES", "2"))
    LLM_TEMPERATURE: float = float(os.getenv("LLM_TEMPERATURE", "0.1"))
    LLM_MAX_TOKENS: int = int(os.getenv("LLM_MAX_TOKENS", "2048"))

    # Legacy Groq configuration compatibility
    GROQ_TEMPERATURE: float = 0.1
    GROQ_MAX_TOKENS: int = 4096

    # RAG & ChromaDB
    CHROMA_PERSIST_DIR: str = _DEFAULT_CHROMA_DIR
    EMBEDDING_MODEL_NAME: str = "all-MiniLM-L6-v2"

    # Financial Compliance & Policy Controls
    AUTO_APPROVAL_THRESHOLD_INR: float = 25000.0
    PII_REDACTION_ENABLED: bool = True

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )


settings = Settings()
