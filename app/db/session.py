from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import get_settings

settings = get_settings()
# pool_pre_ping breaks aiomysql (ping() requires reconnect=); use pool_recycle instead
engine = create_async_engine(
    settings.database_url,
    echo=settings.database_echo,
    pool_pre_ping=False,
    pool_recycle=3600,
    pool_size=20,
    max_overflow=40,
)
async_session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with async_session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
