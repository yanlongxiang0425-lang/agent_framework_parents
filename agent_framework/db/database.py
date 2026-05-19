"""
数据库连接模块
基于SQLAlchemy的异步数据库管理
"""
from typing import AsyncGenerator, Optional
from contextlib import asynccontextmanager
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
    AsyncEngine
)
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy import Column, String, Text, DateTime, JSON, text
from datetime import datetime

from agent_framework.config.settings import settings
from agent_framework.config.logging_config import get_logger

logger = get_logger(__name__)


class Base(DeclarativeBase):
    """SQLAlchemy基类"""
    pass


class DatabaseManager:
    """数据库管理器（支持关系库 / 向量库独立连接）"""

    _engines: dict[str, AsyncEngine] = {}
    _session_factories: dict[str, async_sessionmaker] = {}

    def __init__(self, name: str, url_getter: str):
        self.name = name
        self._url_getter = url_getter

    def _get_url(self) -> str:
        return getattr(settings, self._url_getter)

    async def initialize(self) -> None:
        """初始化数据库连接"""
        if self.name not in self._engines:
            url = self._get_url()
            engine = create_async_engine(
                url,
                echo=settings.debug,
                pool_size=10,
                max_overflow=20,
                pool_pre_ping=True,
            )
            self._engines[self.name] = engine
            self._session_factories[self.name] = async_sessionmaker(
                engine,
                class_=AsyncSession,
                expire_on_commit=False,
            )
            logger.info(f"数据库连接池已初始化: {self.name} ({url.split('@')[-1]})")
    
    async def close(self) -> None:
        """关闭数据库连接"""
        engine = self._engines.pop(self.name, None)
        self._session_factories.pop(self.name, None)
        if engine:
            await engine.dispose()
            logger.info(f"数据库连接池已关闭: {self.name}")

    @asynccontextmanager
    async def get_session(self) -> AsyncGenerator[AsyncSession, None]:
        """获取数据库会话"""
        if self.name not in self._session_factories:
            await self.initialize()

        async with self._session_factories[self.name]() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise
    
    async def test_connection(self) -> bool:
        """测试数据库连接"""
        try:
            async with self.get_session() as session:
                await session.execute(text("SELECT 1"))
            logger.info("数据库连接测试成功")
            return True
        except Exception as e:
            logger.error(f"数据库连接测试失败: {e}")
            return False


# 关系库：会话、日志等业务表
db_manager = DatabaseManager("postgres", "async_postgres_url")
# 向量库：PGVector 文档向量表
vector_db_manager = DatabaseManager("pgvector", "async_pgvector_url")


# 会话模型
class ConversationSession(Base):
    """会话记录表"""
    __tablename__ = "conversation_sessions"
    
    id = Column(String(36), primary_key=True)
    user_id = Column(String(100), index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    extra_metadata = Column("metadata", JSON, default=dict)


class ConversationMessage(Base):
    """会话消息表"""
    __tablename__ = "conversation_messages"
    
    id = Column(String(36), primary_key=True)
    session_id = Column(String(36), index=True)
    role = Column(String(20))
    content = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    extra_metadata = Column("metadata", JSON, default=dict)


class AgentExecutionLog(Base):
    """Agent执行日志表"""
    __tablename__ = "agent_execution_logs"
    
    id = Column(String(36), primary_key=True)
    session_id = Column(String(36), index=True)
    agent_name = Column(String(100))
    input_data = Column(JSON)
    output_data = Column(JSON)
    status = Column(String(20))
    error_message = Column(Text, nullable=True)
    started_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)
    duration_ms = Column(String(20), nullable=True)

