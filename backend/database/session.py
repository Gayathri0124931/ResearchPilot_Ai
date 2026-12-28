"""Database connection. PostgreSQL in Docker, SQLite for a quick local start."""

from functools import lru_cache

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.pool import StaticPool

from backend.config import get_settings


class Base(DeclarativeBase):
    pass


@lru_cache
def get_sessions() -> sessionmaker[Session]:
    url = get_settings().database_url
    options = {}
    if url.startswith("sqlite"):
        options["connect_args"] = {"check_same_thread": False, "timeout": 30}
        if url in ("sqlite://", "sqlite:///:memory:"):
            options["poolclass"] = StaticPool
    engine = create_engine(url, pool_pre_ping=True, **options)
    return sessionmaker(engine, expire_on_commit=False)
