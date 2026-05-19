"""
LLM基础接口模块
定义LLM适配层的统一接口
"""
from abc import ABC, abstractmethod
from typing import Any, List, Optional
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage


class BaseLLMAdapter(ABC):
    """LLM适配器基类"""
    
    def __init__(
        self,
        model_name: str,
        temperature: float = 0.7,
        max_tokens: int = 4096,
        **kwargs
    ):
        self.model_name = model_name
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.kwargs = kwargs
        self._model: Optional[BaseChatModel] = None
    
    @abstractmethod
    def get_model(self) -> BaseChatModel:
        """获取LangChain聊天模型实例"""
        pass
    
    @abstractmethod
    async def ainvoke(
        self,
        messages: List[BaseMessage],
        **kwargs
    ) -> BaseMessage:
        """异步调用模型"""
        pass
    
    def invoke(
        self,
        messages: List[BaseMessage],
        **kwargs
    ) -> BaseMessage:
        """同步调用模型"""
        model = self.get_model()
        return model.invoke(messages, **kwargs)
    
    def bind_tools(self, tools: List[Any], **kwargs) -> "BaseLLMAdapter":
        """绑定工具到模型"""
        if self._model:
            self._model = self._model.bind_tools(tools, **kwargs)
        return self
    
    def with_structured_output(self, schema: Any, **kwargs) -> "BaseLLMAdapter":
        """配置结构化输出"""
        if self._model:
            self._model = self._model.with_structured_output(schema, **kwargs)
        return self

