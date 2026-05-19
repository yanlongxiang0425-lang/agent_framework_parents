"""
LangChain & LangGraph智能体框架
主应用入口
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from agent_framework.config.settings import settings
from agent_framework.config.logging_config import setup_logging, get_logger
from agent_framework.api.routes import router as api_router
from agent_framework.db.database import db_manager, vector_db_manager
from agent_framework.db.cache import redis_cache

# 设置日志
setup_logging(level="DEBUG" if settings.debug else "INFO")

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    应用生命周期管理
    """
    logger.info(f"启动 {settings.app_name} v{settings.app_version}")
    
    try:
        await db_manager.initialize()
        await vector_db_manager.initialize()
        logger.info("数据库与向量库连接初始化完成")
        
        await redis_cache.initialize()
        logger.info("Redis初始化完成")
        
        logger.info("应用启动成功")
        
    except Exception as e:
        logger.error(f"应用启动失败: {e}")
        raise
    
    yield
    
    logger.info("关闭应用...")
    
    try:
        await db_manager.close()
        await vector_db_manager.close()
        await redis_cache.close()
        logger.info("资源清理完成")
    except Exception as e:
        logger.error(f"资源清理失败: {e}")


# 创建FastAPI应用
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="""
## LangChain & LangGraph智能体框架

基于以下技术栈构建的智能体开发框架:

- **LangChain 1.3.x**: LLM抽象层，支持多模型适配
- **LangGraph 1.2.x**: Agent工作流编排，支持状态机和检查点
- **FastAPI**: 高性能异步Web框架
- **PostgreSQL + PGVector**: 结构化存储和向量检索
- **Redis**: 会话缓存和短期记忆
- **LangSmith**: 监控与调试

### 核心功能

- 多种Agent工作流模板（对话型、工具调用型、ReAct）
- 灵活的工具注册和发现机制
- 向量检索与重排
- 会话管理与状态持久化
- 流式响应支持
    """,
    lifespan=lifespan
)

# 配置CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(api_router, prefix="/api/v1")


@app.get("/")
async def root():
    """根路径"""
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "docs": "/docs",
        "health": "/api/v1/health"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.app_host,
        port=settings.app_port,
        reload=settings.debug,
    )
