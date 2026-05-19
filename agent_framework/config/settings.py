"""
核心配置模块
基于 Pydantic Settings 的环境配置管理
"""
from pathlib import Path
from typing import Literal, Optional
from urllib.parse import quote_plus

from pydantic import Field, computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict

# 项目根目录（agent_framework 上一级），保证无论从哪启动都能读到 .env
_PROJECT_ROOT = Path(__file__).resolve().parents[2]
_ENV_FILE = _PROJECT_ROOT / ".env"


def _build_db_url(
    driver: str,
    user: str,
    password: str,
    host: str,
    port: int,
    database: str,
) -> str:
    """构建数据库连接 URL（密码自动 URL 编码）。"""
    return (
        f"{driver}://{quote_plus(user)}:{quote_plus(password)}"
        f"@{host}:{port}/{database}"
    )


class Settings(BaseSettings):
    """应用配置类"""

    model_config = SettingsConfigDict(
        env_file=str(_ENV_FILE) if _ENV_FILE.exists() else ".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ============ 应用配置 ============
    app_name: str = Field(default="Enterprise Agent Framework", description="应用名称")
    app_version: str = Field(default="0.1.0", description="应用版本")
    debug: bool = Field(default=False, description="调试模式")

    # ============ 模型后端：commercial | opensource ============
    model_backend: Literal["commercial", "opensource"] = Field(
        default="commercial",
        description="LLM 调用后端：商业模型(Qwen API) 或开源本地模型",
    )

    # ============ Qwen / OpenAI 兼容 API（商业模型统一入口） ============
    qwen_api_key: Optional[str] = Field(default=None, description="阿里云 Qwen API Key")
    qwen_api_base: str = Field(
        default="https://dashscope.aliyuncs.com/compatible-mode/v1",
        description="Qwen OpenAI 兼容 API Base",
    )

    # 兼容 langchain-openai（未显式配置时回退到 Qwen）
    openai_api_key: Optional[str] = Field(default=None, description="OpenAI 兼容 API Key")
    openai_api_base: Optional[str] = Field(default=None, description="OpenAI 兼容 API Base")
    openai_model: Optional[str] = Field(default=None, description="默认对话模型")

    anthropic_api_key: Optional[str] = Field(default=None, description="Anthropic API Key")
    anthropic_model: str = Field(
        default="claude-3-5-sonnet-20241022",
        description="Anthropic 模型",
    )

    llm_temperature: float = Field(default=0.7, description="LLM 温度")
    llm_max_tokens: int = Field(default=4096, description="LLM 最大 token")

    # ============ 商业模型（Qwen API） ============
    router_model: str = Field(default="qwen-flash", description="路由/分类模型")
    main_model: str = Field(default="qwen-plus", description="主推理模型")
    commercial_embedding_model: str = Field(
        default="text-embedding-v3",
        description="商业 Embedding 模型",
    )
    commercial_rerank_model: str = Field(
        default="qwen3-rerank",
        description="商业 Rerank 模型",
    )

    # ============ 开源模型（本地 HuggingFace / FlagEmbedding） ============
    opensource_router_model: str = Field(
        default="Qwen/Qwen2.5-14B-Instruct",
        description="开源路由/分类模型",
    )
    opensource_main_model: str = Field(
        default="Qwen/Qwen2.5-32B-Instruct",
        description="开源主推理模型",
    )
    opensource_embedding_model: str = Field(
        default="BAAI/bge-m3",
        description="开源 Embedding 模型",
    )
    opensource_rerank_model: str = Field(
        default="BAAI/bge-reranker-v2-m3",
        description="开源 Rerank 模型",
    )
    embedding_device: str = Field(default="cpu", description="本地 Embedding 设备")
    embedding_dimension: int = Field(default=1024, description="向量维度(bge-m3=1024)")

    # ============ 业务默认（对话 / RAG） ============
    default_llm_provider: str = Field(
        default="openai",
        description="默认 LLM 提供方(走 Qwen 兼容 API 时填 openai)",
    )
    default_chat_system_prompt: str = Field(
        default="你是一个智能助手，请根据用户的问题给出专业、准确的回答。",
        description="默认对话系统提示词",
    )
    rag_chunk_size: int = Field(default=500, description="RAG 默认分片大小")
    rag_chunk_overlap: int = Field(default=50, description="RAG 默认分片重叠")
    token_counter_model: str = Field(
        default="gpt-4",
        description="Token 分片计数参考模型名",
    )
    session_ttl_seconds: int = Field(default=3600, description="Redis 会话过期秒数")

    # ============ 服务监听 ============
    app_host: str = Field(default="0.0.0.0", description="服务监听地址")
    app_port: int = Field(default=8000, description="服务监听端口")

    # ============ LangSmith ============
    langsmith_api_key: Optional[str] = Field(default=None)
    langsmith_project: str = Field(default="agent-framework")
    langsmith_tracing: bool = Field(default=True)

    # ============ 关系型 PostgreSQL（会话、日志等） ============
    postgres_host: str = Field(default="localhost", description="关系库主机")
    postgres_port: int = Field(default=5432, description="关系库端口")
    postgres_user: str = Field(default="postgres", description="关系库用户")
    postgres_password: str = Field(default="postgres", description="关系库密码")
    postgres_db: str = Field(default="agent_db", description="关系库库名")

    # ============ PGVector 向量库 ============
    pgvector_host: str = Field(default="localhost", description="向量库主机")
    pgvector_port: int = Field(default=5432, description="向量库端口")
    pgvector_user: str = Field(default="postgres", description="向量库用户")
    pgvector_password: str = Field(default="postgres", description="向量库密码")
    pgvector_db: str = Field(default="postgres", description="向量库库名")

    # ============ Redis 缓存 ============
    redis_host: str = Field(default="localhost", description="Redis 主机")
    redis_port: int = Field(default=6379, description="Redis 端口")
    redis_password: Optional[str] = Field(default=None, description="Redis 密码")
    redis_db: int = Field(default=0, description="Redis DB 索引")

    # ============ Agent ============
    agent_max_iterations: int = Field(default=10)
    agent_timeout: int = Field(default=300)
    checkpoint_enabled: bool = Field(default=True)

    @computed_field  # type: ignore[prop-decorator]
    @property
    def effective_openai_api_key(self) -> Optional[str]:
        return self.openai_api_key or self.qwen_api_key

    @computed_field  # type: ignore[prop-decorator]
    @property
    def effective_openai_api_base(self) -> str:
        return self.openai_api_base or self.qwen_api_base

    @computed_field  # type: ignore[prop-decorator]
    @property
    def effective_openai_model(self) -> str:
        if self.openai_model:
            return self.openai_model
        return self.main_model if self.model_backend == "commercial" else self.opensource_main_model

    @computed_field  # type: ignore[prop-decorator]
    @property
    def active_router_model(self) -> str:
        return (
            self.router_model
            if self.model_backend == "commercial"
            else self.opensource_router_model
        )

    @computed_field  # type: ignore[prop-decorator]
    @property
    def active_main_model(self) -> str:
        return (
            self.main_model
            if self.model_backend == "commercial"
            else self.opensource_main_model
        )

    @computed_field  # type: ignore[prop-decorator]
    @property
    def embedding_model(self) -> str:
        """本地向量入库使用的 Embedding 模型（固定走开源 bge-m3）。"""
        return self.opensource_embedding_model

    @computed_field  # type: ignore[prop-decorator]
    @property
    def rerank_model(self) -> str:
        """本地 Rerank 使用的模型（FlagEmbedding）。"""
        return self.opensource_rerank_model

    @computed_field  # type: ignore[prop-decorator]
    @property
    def gateway_embedding_model(self) -> str:
        return (
            self.commercial_embedding_model
            if self.model_backend == "commercial"
            else self.opensource_embedding_model
        )

    @computed_field  # type: ignore[prop-decorator]
    @property
    def gateway_rerank_model(self) -> str:
        return (
            self.commercial_rerank_model
            if self.model_backend == "commercial"
            else self.opensource_rerank_model
        )

    def get_gateway_model_name(self, task_key: str) -> str:
        """按任务类型键获取当前生效的模型名。"""
        mapping = {
            "router": self.active_router_model,
            "main": self.active_main_model,
            "embedding": self.gateway_embedding_model,
            "rerank": self.gateway_rerank_model,
        }
        return mapping[task_key]

    @property
    def postgres_url(self) -> str:
        return _build_db_url(
            "postgresql",
            self.postgres_user,
            self.postgres_password,
            self.postgres_host,
            self.postgres_port,
            self.postgres_db,
        )

    @property
    def async_postgres_url(self) -> str:
        return _build_db_url(
            "postgresql+asyncpg",
            self.postgres_user,
            self.postgres_password,
            self.postgres_host,
            self.postgres_port,
            self.postgres_db,
        )

    @property
    def pgvector_url(self) -> str:
        return _build_db_url(
            "postgresql",
            self.pgvector_user,
            self.pgvector_password,
            self.pgvector_host,
            self.pgvector_port,
            self.pgvector_db,
        )

    @property
    def async_pgvector_url(self) -> str:
        return _build_db_url(
            "postgresql+asyncpg",
            self.pgvector_user,
            self.pgvector_password,
            self.pgvector_host,
            self.pgvector_port,
            self.pgvector_db,
        )

    @property
    def redis_url(self) -> str:
        if self.redis_password:
            pwd = quote_plus(self.redis_password)
            return f"redis://:{pwd}@{self.redis_host}:{self.redis_port}/{self.redis_db}"
        return f"redis://{self.redis_host}:{self.redis_port}/{self.redis_db}"


settings = Settings()
