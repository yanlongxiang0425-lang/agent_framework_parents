"""
Model Gateway核心模块
按任务类型路由到不同的商业模型
"""
from typing import Dict, Any
from enum import Enum
from dataclasses import dataclass

from langchain_core.language_models import BaseChatModel
from langchain_openai import ChatOpenAI

from agent_framework.config.settings import settings
from agent_framework.config.logging_config import get_logger

logger = get_logger(__name__)


class TaskType(str, Enum):
    """
    任务类型枚举
    
    根据model.txt定义的4种商业模型类型：
    - ROUTER: 路由/分类模型 - 业务域分类/物料分类辅助
    - MAIN: 主推理模型 - 指标推导、口径解释
    - EMBEDDING: Embedding模型 - 知识入库与查询
    - RERANK: Rerank模型 - 召回结果重排
    """
    ROUTER = "router"           # qwen-flash
    MAIN = "main"               # qwen-plus
    EMBEDDING = "embedding"     # text-embedding-v3
    RERANK = "rerank"           # qwen3-rerank


@dataclass
class ModelConfig:
    """模型配置"""
    model_name: str
    api_base: str
    api_key: str
    temperature: float = 0.7
    max_tokens: int = 4096


class ModelGateway:
    """
    模型网关
    
    功能：
    1. 按任务类型路由到不同的商业模型
    2. 统一模型访问接口
    3. 模型实例缓存
    """
    
    # 任务类型与配置键的映射
    TASK_MODEL_MAPPING = {
        TaskType.ROUTER: "active_router_model",
        TaskType.MAIN: "active_main_model",
        TaskType.EMBEDDING: "gateway_embedding_model",
        TaskType.RERANK: "gateway_rerank_model",
    }
    
    def __init__(self):
        """初始化模型网关"""
        self._model_cache: Dict[str, BaseChatModel] = {}
        
        logger.info(f"Model Gateway初始化")
        logger.info(f"模型后端: {settings.model_backend}")
        logger.info(f"路由模型: {settings.active_router_model}")
        logger.info(f"主推理模型: {settings.active_main_model}")
        logger.info(f"Embedding模型: {settings.gateway_embedding_model}")
        logger.info(f"Rerank模型: {settings.gateway_rerank_model}")
    
    def get_model_config(self, task_type: TaskType) -> ModelConfig:
        """
        获取指定任务类型的模型配置
        
        Args:
            task_type: 任务类型
        
        Returns:
            模型配置
        """
        model_name = getattr(settings, self.TASK_MODEL_MAPPING[task_type])
        
        logger.info(f"任务类型: {task_type.value} -> 模型: {model_name}")
        
        return ModelConfig(
            model_name=model_name,
            api_base=settings.effective_openai_api_base,
            api_key=settings.effective_openai_api_key or "",
            temperature=settings.llm_temperature,
            max_tokens=settings.llm_max_tokens,
        )
    
    def get_model(self, task_type: TaskType, **kwargs) -> BaseChatModel:
        """
        获取指定任务类型的模型实例
        
        Args:
            task_type: 任务类型
            **kwargs: 额外参数（temperature, max_tokens等）
        
        Returns:
            LLM模型实例
        """
        # 检查缓存
        cache_key = f"{task_type.value}"
        if cache_key in self._model_cache and not kwargs:
            logger.debug(f"从缓存获取模型: {cache_key}")
            return self._model_cache[cache_key]
        
        # 获取模型配置
        config = self.get_model_config(task_type)
        
        # 合并参数
        temperature = kwargs.get("temperature", config.temperature)
        max_tokens = kwargs.get("max_tokens", config.max_tokens)
        
        # 创建模型实例
        model = ChatOpenAI(
            model=config.model_name,
            temperature=temperature,
            max_tokens=max_tokens,
            api_key=config.api_key,
            base_url=config.api_base,
        )
        
        # 缓存模型实例
        if not kwargs:
            self._model_cache[cache_key] = model
        
        logger.info(f"创建模型实例: {config.model_name}")
        return model
    
    def get_current_config(self) -> Dict[str, Any]:
        """
        获取当前配置信息
        
        Returns:
            配置信息字典
        """
        config_info = {
            "api_base": settings.qwen_api_base,
            "models": {}
        }
        
        for task_type in TaskType:
            model_config = self.get_model_config(task_type)
            config_info["models"][task_type.value] = {
                "model_name": model_config.model_name,
                "description": self._get_task_description(task_type)
            }
        
        return config_info
    
    def _get_task_description(self, task_type: TaskType) -> str:
        """获取任务类型描述"""
        descriptions = {
            TaskType.ROUTER: "路由/分类模型 - 业务域分类/物料分类辅助",
            TaskType.MAIN: "主推理模型 - 指标推导、口径解释",
            TaskType.EMBEDDING: "Embedding模型 - 知识入库与查询",
            TaskType.RERANK: "Rerank模型 - 召回结果重排"
        }
        return descriptions.get(task_type, "")
    
    def route_task(self, task_description: str, **kwargs) -> BaseChatModel:
        """
        根据任务描述路由到合适的模型
        
        Args:
            task_description: 任务描述
            **kwargs: 额外参数
        
        Returns:
            LLM模型实例
        """
        # 简单的任务分类逻辑（可根据业务需求扩展）
        task_lower = task_description.lower()
        
        if any(keyword in task_lower for keyword in ["分类", "路由", "classify", "route"]):
            task_type = TaskType.ROUTER
        elif any(keyword in task_lower for keyword in ["embedding", "向量化", "嵌入"]):
            task_type = TaskType.EMBEDDING
        elif any(keyword in task_lower for keyword in ["rerank", "重排", "排序"]):
            task_type = TaskType.RERANK
        else:
            # 默认使用主推理模型
            task_type = TaskType.MAIN
        
        logger.info(f"任务路由: '{task_description}' -> {task_type.value}")
        return self.get_model(task_type, **kwargs)


# 全局Model Gateway实例
_gateway_instance = None


def get_gateway() -> ModelGateway:
    """
    获取全局Model Gateway实例
    
    Returns:
        ModelGateway实例
    """
    global _gateway_instance
    
    if _gateway_instance is None:
        _gateway_instance = ModelGateway()
    
    return _gateway_instance


def get_model_for_task(task_type: TaskType, **kwargs) -> BaseChatModel:
    """
    快捷方法：获取指定任务类型的模型
    
    Args:
        task_type: 任务类型
        **kwargs: 额外参数
    
    Returns:
        LLM模型实例
    """
    gateway = get_gateway()
    return gateway.get_model(task_type, **kwargs)
