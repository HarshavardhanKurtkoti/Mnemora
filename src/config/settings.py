import os
from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Literal, Optional
from pydantic import BaseModel, Field, SecretStr, field_validator

load_dotenv()


class WorkspaceKey(BaseModel, extra="forbid"):
    workspace: str = Field(pattern=r"^[a-z][a-z0-9_-]{0,31}$")
    role: Literal["viewer", "editor"]
    digest: str = Field(pattern=r"^[a-f0-9]{64}$", repr=False)


class Settings(BaseSettings):
    WORKSPACE_KEYS: list[WorkspaceKey] = Field(default_factory=list, repr=False)
    CORS_ORIGINS: list[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]

    @field_validator("WORKSPACE_KEYS")
    @classmethod
    def unique_keys(cls, keys):
        if len({key.digest for key in keys}) != len(keys):
            raise ValueError("Each workspace key must have a unique digest")
        return keys

    @field_validator("CORS_ORIGINS")
    @classmethod
    def exact_origins(cls, origins):
        if any("*" in origin for origin in origins):
            raise ValueError("CORS origins must be explicit")
        return origins

    @property
    def production(self) -> bool:
        env = os.getenv("APP_ENV") or os.getenv("APP") or ""
        return env.lower() in {"prod", "production"} or bool(os.getenv("RENDER"))

    # App Settings
    APP_NAME: str = "Production RAG System"
    API_V1_STR: str = "/api/v1"
    
    # LLM Provider Configuration
    # Supports 'openai', 'groq', or 'local'
    LLM_PROVIDER: str = "openai"
    OPENAI_API_KEY: Optional[str] = None
    GROQ_API_KEY: Optional[str] = None
    
    # Model Configuration
    LLM_MODEL_NAME: str = "gpt-4o-mini"
    EMBEDDING_MODEL_NAME: str = "text-embedding-3-small"
    LOCAL_EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"
    CROSS_ENCODER_MODEL: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"
    
    REDIS_URL: SecretStr | None = None
    EMBEDDING_CACHE_SECONDS: int = Field(300, ge=0, le=86400)
    QUERY_LIMIT_PER_MINUTE: int = Field(60, ge=1)
    UPLOAD_LIMIT_PER_MINUTE: int = Field(12, ge=1)

    # Retrieval Configuration
    QDRANT_URL: Optional[str] = None
    QDRANT_API_KEY: Optional[str] = None
    CHUNK_SIZE: int = 800
    CHUNK_OVERLAP: int = 100
    
    # Hybrid Search Settings
    TOP_K_VECTOR: int = 10
    TOP_K_BM25: int = 10
    FINAL_TOP_K_AFTER_RERANK: int = 5
    
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", case_sensitive=True)

settings = Settings()
