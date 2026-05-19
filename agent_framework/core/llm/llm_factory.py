"""
LLM工厂模块
根据配置创建不同的LLM实例
适配LangChain 1.3.x版本
"""
from typing import Dict, Optional, Type
from langchain_core.language_models import BaseChatModel
from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic

from agent_framework.config.settings import settings
from agent_framework.core.llm.base import BaseLLMAdapter


class OpenAIAdapter(BaseLLMAdapter):
    """OpenAI模型适配器"""
    
    def get_model(self) -> BaseChatModel:
        if self._model is None:
            # LangChain 1.3.x API更新: 使用api_key和base_url参数
            self._model = ChatOpenAI(
                model=self.model_name or settings.effective_openai_model,
                temperature=self.temperature,
                max_tokens=self.max_tokens,
                api_key=settings.effective_openai_api_key,
                base_url=settings.effective_openai_api_base,
                **self.kwargs
            )
        return self._model
    
    async def ainvoke(self, messages, **kwargs):
        model = self.get_model()
        return await model.ainvoke(messages, **kwargs)


class AnthropicAdapter(BaseLLMAdapter):
    """Anthropic模型适配器"""
    
    def get_model(self) -> BaseChatModel:
        if self._model is None:
            # LangChain 1.3.x API更新: 使用api_key参数
            self._model = ChatAnthropic(
                model=self.model_name,
                temperature=self.temperature,
                max_tokens=self.max_tokens,
                api_key=settings.anthropic_api_key,
                **self.kwargs
            )
        return self._model
    
    async def ainvoke(self, messages, **kwargs):
        model = self.get_model()
        return await model.ainvoke(messages, **kwargs)


class LLMFactory:
    """LLM工厂类"""
    
    _adapters: Dict[str, Type[BaseLLMAdapter]] = {
        "openai": OpenAIAdapter,
        "anthropic": AnthropicAdapter,
    }
    
    @classmethod
    def register_adapter(cls, name: str, adapter_class: Type[BaseLLMAdapter]):
        """注册新的适配器"""
        cls._adapters[name] = adapter_class
    
    @classmethod
    def create(
        cls,
        provider: Optional[str] = None,
        model_name: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> BaseLLMAdapter:
        """创建LLM适配器"""
        provider = (provider or settings.default_llm_provider).lower()
        
        if provider not in cls._adapters:
            raise ValueError(f"不支持的LLM提供商: {provider}")
        
        if model_name is None:
            model_name = (
                settings.effective_openai_model
                if provider == "openai"
                else settings.anthropic_model
            )
        if temperature is None:
            temperature = settings.llm_temperature
        if max_tokens is None:
            max_tokens = settings.llm_max_tokens
        
        adapter_class = cls._adapters[provider]
        return adapter_class(
            model_name=model_name,
            temperature=temperature,
            max_tokens=max_tokens,
            **kwargs
        )
    
    @classmethod
    def get_default(cls) -> BaseLLMAdapter:
        """获取默认LLM适配器"""
        return cls.create(provider=settings.default_llm_provider)


def get_llm(provider: Optional[str] = None, **kwargs) -> BaseLLMAdapter:
    """获取LLM实例"""
    return LLMFactory.create(provider=provider, **kwargs)

