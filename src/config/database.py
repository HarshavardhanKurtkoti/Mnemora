import os
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from src.config.settings import settings


def build_engine(url: str | None):
    if not url:
        if settings.production:
            raise RuntimeError("DATABASE_URL is required in production")
        url = "sqlite:///./data/mnemora.db"

    if url.startswith("sqlite"):
        if settings.production:
            raise RuntimeError("Production requires persistent PostgreSQL storage")
        path = url.removeprefix("sqlite:///")
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        return create_engine(url, connect_args={"check_same_thread": False})

    url = url.replace("postgres://", "postgresql://", 1)
    return create_engine(url, connect_args={"connect_timeout": 5}, pool_pre_ping=True)


engine = build_engine(os.getenv("DATABASE_URL"))
ACTIVE_DB_TYPE = "SQLite (Local DB)" if engine.dialect.name == "sqlite" else "PostgreSQL"
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    with SessionLocal() as db:
        yield db
