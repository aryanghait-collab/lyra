import json
from datetime import datetime
from sqlalchemy import Column, String, Text, Integer, Float, DateTime, Boolean, JSON
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from app.config import settings
import os

os.makedirs("./data", exist_ok=True)

engine = create_async_engine(settings.database_url, echo=False)
AsyncSessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


class DBRegistry(Base):
    """Persistent registry of all knowledge databases."""
    __tablename__ = "db_registry"

    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    description = Column(Text, nullable=False)
    collection_name = Column(String, nullable=False, unique=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class SessionLog(Base):
    """Logs every discussion for audit / replay."""
    __tablename__ = "session_logs"

    id = Column(String, primary_key=True)
    user_message = Column(Text)
    agents_config = Column(JSON)
    discussion_log = Column(JSON, default=list)
    conclusion = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class AgentProfile(Base):
    """Stores user-configured intelligence agents."""
    __tablename__ = "agents"

    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    provider = Column(String, nullable=False)
    model = Column(String, nullable=False)
    system_instruction = Column(Text, nullable=False)
    max_turns = Column(Integer, default=1)
    temperature = Column(Float, default=0.7)
    use_web_search = Column(Boolean, default=False)
    use_tools = Column(Boolean, default=True)
    order_index = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)


async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def get_session() -> AsyncSession:
    async with AsyncSessionLocal() as session:
        yield session
