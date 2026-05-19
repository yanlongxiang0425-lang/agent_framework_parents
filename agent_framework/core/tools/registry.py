"""
工具注册表模块
管理工具的注册和发现
"""
from typing import Dict, List, Optional, Type
from langchain_core.tools import BaseTool

from agent_framework.config.logging_config import get_logger

logger = get_logger(__name__)


class ToolRegistry:
    """工具注册表"""
    
    _instance: Optional["ToolRegistry"] = None
    _tools: Dict[str, BaseTool] = {}
    _categories: Dict[str, List[str]] = {}
    
    def __new__(cls) -> "ToolRegistry":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._tools = {}
            cls._instance._categories = {}
        return cls._instance
    
    @classmethod
    def get_instance(cls) -> "ToolRegistry":
        """获取单例实例"""
        return cls()
    
    def register(
        self,
        tool: BaseTool,
        category: Optional[str] = None,
        override: bool = False
    ) -> "ToolRegistry":
        """注册工具"""
        if tool.name in self._tools and not override:
            logger.warning(f"工具 '{tool.name}' 已存在，跳过注册")
            return self
        
        self._tools[tool.name] = tool
        
        if category:
            if category not in self._categories:
                self._categories[category] = []
            if tool.name not in self._categories[category]:
                self._categories[category].append(tool.name)
        
        logger.info(f"注册工具: {tool.name}" + (f" (分类: {category})" if category else ""))
        return self
    
    def unregister(self, name: str) -> bool:
        """注销工具"""
        if name in self._tools:
            del self._tools[name]
            for category, tools in self._categories.items():
                if name in tools:
                    tools.remove(name)
            logger.info(f"注销工具: {name}")
            return True
        return False
    
    def get(self, name: str) -> Optional[BaseTool]:
        """获取工具"""
        return self._tools.get(name)
    
    def get_all(self) -> List[BaseTool]:
        """获取所有工具"""
        return list(self._tools.values())
    
    def get_by_category(self, category: str) -> List[BaseTool]:
        """按分类获取工具"""
        tool_names = self._categories.get(category, [])
        return [self._tools[name] for name in tool_names if name in self._tools]
    
    def get_names(self) -> List[str]:
        """获取所有工具名称"""
        return list(self._tools.keys())
    
    def get_categories(self) -> List[str]:
        """获取所有分类"""
        return list(self._categories.keys())
    
    def exists(self, name: str) -> bool:
        """检查工具是否存在"""
        return name in self._tools
    
    def clear(self) -> None:
        """清空所有工具"""
        self._tools.clear()
        self._categories.clear()
        logger.info("已清空所有工具")
    
    def search(self, query: str) -> List[BaseTool]:
        """搜索工具"""
        query = query.lower()
        results = []
        for tool in self._tools.values():
            if (query in tool.name.lower() or 
                query in tool.description.lower()):
                results.append(tool)
        return results


# 全局注册表实例
registry = ToolRegistry.get_instance()


def register_tool(
    name: Optional[str] = None,
    category: Optional[str] = None
) -> callable:
    """注册工具装饰器"""
    def decorator(func_or_class):
        if callable(func_or_class):
            from agent_framework.core.tools.base import tool
            
            tool_name = name or func_or_class.__name__
            t = tool(name=tool_name)(func_or_class)
            registry.register(t, category=category)
            return t
        return func_or_class
    
    return decorator


def get_registry() -> ToolRegistry:
    """获取全局注册表"""
    return registry

