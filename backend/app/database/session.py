"""Database and cache session factories."""

from __future__ import annotations

from collections.abc import AsyncGenerator

from redis.asyncio import Redis, from_url as redis_from_url
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine

from app.core.config.settings import get_settings

settings = get_settings()

engine: AsyncEngine = create_async_engine(
    settings.database_url,
    echo=settings.database_echo,
    future=True,
    pool_pre_ping=True,
)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
    autocommit=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Yield an async database session for request-scoped dependencies."""

    async with AsyncSessionLocal() as session:
        yield session


def get_redis_client() -> Redis:
    """Create a Redis client for caching, rate limiting, and token revocation."""

    return redis_from_url(settings.redis_url, encoding="utf-8", decode_responses=True)


async def dispose_engine() -> None:
    """Dispose the shared database engine during application shutdown."""

    await engine.dispose()
