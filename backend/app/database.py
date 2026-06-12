from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import DeclarativeBase
from app.config import get_settings

settings = get_settings()

# 数据库连接池配置（支持从环境变量配置）
# 注意：多 worker 模式下，总连接数 = (pool_size + max_overflow) * workers
pool_size = getattr(settings, 'db_pool_size', 5)
max_overflow = getattr(settings, 'db_max_overflow', 5)

engine = create_async_engine(
    settings.database_url,
    echo=settings.debug,
    pool_size=pool_size,
    max_overflow=max_overflow,
    pool_timeout=30,
    pool_recycle=1800,  # 30 分钟
    pool_pre_ping=True,
)
async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


async def get_db() -> AsyncSession:
    async with async_session() as session:
        try:
            yield session
        finally:
            await session.rollback()
            await session.close()


async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
