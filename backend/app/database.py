import logging
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
from backend.app.config import settings

logger = logging.getLogger(__name__)

Base = declarative_base()

# Engine and sessionmaker
engine = None
_sessionmaker = None

async def init_db_engine():
    global engine, _sessionmaker
    
    # Try configured primary database URL first
    primary_url = settings.DATABASE_URL
    try:
        test_engine = create_async_engine(
            primary_url,
            echo=False,
            future=True,
            connect_args={"timeout": 5} if "postgresql" in primary_url else {}
        )
        async with test_engine.connect() as conn:
            pass
        engine = test_engine
        logger.info(f"Connected to primary database: {primary_url.split('@')[-1] if '@' in primary_url else primary_url}")
    except Exception as e:
        logger.warning(f"Could not connect to primary database ({e}). Falling back to local SQLite: {settings.SQLITE_FALLBACK_URL}")
        engine = create_async_engine(
            settings.SQLITE_FALLBACK_URL,
            echo=False,
            future=True,
            connect_args={"check_same_thread": False}
        )
    
    _sessionmaker = async_sessionmaker(
        bind=engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autocommit=False,
        autoflush=False
    )
    return engine

def get_sessionmaker():
    global _sessionmaker
    return _sessionmaker

async def get_db():
    global _sessionmaker
    if _sessionmaker is None:
        await init_db_engine()
    async with _sessionmaker() as session:
        try:
            yield session
        finally:
            await session.close()
