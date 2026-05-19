"""
工具基类模块
定义工具的基础类和装饰器
"""
from typing import Any, Callable, Dict, List, Optional, Type
from pydantic import BaseModel, Field
from langchain_core.tools import BaseTool, StructuredTool


class ToolInputSchema(BaseModel):
    """工具输入基类"""
    pass


class ToolOutputSchema(BaseModel):
    """工具输出基类"""
    success: bool = Field(description="执行是否成功")
    result: Any = Field(description="执行结果")
    error: Optional[str] = Field(default=None, description="错误信息")


class BaseAgentTool(BaseTool):
    """Agent工具基类"""
    
    name: str = Field(description="工具名称")
    description: str = Field(description="工具描述")
    args_schema: Type[BaseModel] = Field(description="参数模型")
    version: str = Field(default="1.0.0", description="工具版本")
    author: str = Field(default="", description="作者")
    tags: List[str] = Field(default_factory=list, description="标签")
    
    def _run(self, *args, **kwargs) -> Any:
        """同步执行"""
        return self.execute(*args, **kwargs)
    
    async def _arun(self, *args, **kwargs) -> Any:
        """异步执行"""
        return await self.aexecute(*args, **kwargs)
    
    @abstractmethod
    def execute(self, *args, **kwargs) -> Any:
        """同步执行工具逻辑"""
        pass
    
    async def aexecute(self, *args, **kwargs) -> Any:
        """异步执行工具逻辑"""
        return self.execute(*args, **kwargs)


def tool(
    name: Optional[str] = None,
    description: Optional[str] = None,
    args_schema: Optional[Type[BaseModel]] = None,
    return_direct: bool = False
) -> Callable:
    """工具装饰器"""
    def decorator(func: Callable) -> StructuredTool:
        tool_name = name or func.__name__
        tool_description = description or func.__doc__ or ""
        
        return StructuredTool.from_function(
            func=func,
            name=tool_name,
            description=tool_description,
            args_schema=args_schema,
            return_direct=return_direct
        )
    
    return decorator


def async_tool(
    name: Optional[str] = None,
    description: Optional[str] = None,
    args_schema: Optional[Type[BaseModel]] = None,
    return_direct: bool = False
) -> Callable:
    """异步工具装饰器"""
    def decorator(func: Callable) -> StructuredTool:
        tool_name = name or func.__name__
        tool_description = description or func.__doc__ or ""
        
        return StructuredTool.from_function(
            coroutine=func,
            name=tool_name,
            description=tool_description,
            args_schema=args_schema,
            return_direct=return_direct
        )
    
    return decorator


class ToolBuilder:
    """工具构建器"""
    
    def __init__(self, name: str):
        self.name = name
        self.description = ""
        self.func: Optional[Callable] = None
        self.coroutine: Optional[Callable] = None
        self.args_schema: Optional[Type[BaseModel]] = None
        self.return_direct = False
    
    def with_description(self, description: str) -> "ToolBuilder":
        self.description = description
        return self
    
    def with_function(self, func: Callable) -> "ToolBuilder":
        self.func = func
        return self
    
    def with_coroutine(self, coroutine: Callable) -> "ToolBuilder":
        self.coroutine = coroutine
        return self
    
    def with_args_schema(self, schema: Type[BaseModel]) -> "ToolBuilder":
        self.args_schema = schema
        return self
    
    def with_return_direct(self, return_direct: bool = True) -> "ToolBuilder":
        self.return_direct = return_direct
        return self
    
    def build(self) -> StructuredTool:
        if self.func:
            return StructuredTool.from_function(
                func=self.func,
                name=self.name,
                description=self.description,
                args_schema=self.args_schema,
                return_direct=self.return_direct
            )
        elif self.coroutine:
            return StructuredTool.from_function(
                coroutine=self.coroutine,
                name=self.name,
                description=self.description,
                args_schema=self.args_schema,
                return_direct=self.return_direct
            )
        else:
            raise ValueError("必须提供func或coroutine")

