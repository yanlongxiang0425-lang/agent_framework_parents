"""
MCP工具适配器
将MCP工具转换为LangChain工具格式
"""
from typing import Dict, Any, Optional, Type
from pydantic import BaseModel, Field
from langchain_core.tools import BaseTool

from agent_framework.config.logging_config import get_logger

logger = get_logger(__name__)


class MCPToolInput(BaseModel):
    """MCP工具输入基类"""
    pass


class MCPToolAdapter(BaseTool):
    """
    MCP工具适配器
    
    将MCP服务器的工具转换为LangChain工具格式
    """
    
    name: str = Field(description="工具名称")
    description: str = Field(description="工具描述")
    mcp_server: str = Field(description="MCP服务器名称")
    input_schema: Dict[str, Any] = Field(default_factory=dict, description="输入Schema")
    
    class Config:
        arbitrary_types_allowed = True
    
    def _run(self, *args, **kwargs) -> str:
        """同步执行（不支持）"""
        raise NotImplementedError("MCP工具不支持同步调用，请使用异步方法")
    
    async def _arun(self, *args, **kwargs) -> str:
        """
        异步执行MCP工具
        
        Args:
            **kwargs: 工具参数
        
        Returns:
            执行结果
        """
        from agent_framework.core.mcp.manager import mcp_manager
        
        try:
            result = await mcp_manager.call_tool(
                tool_name=self.name,
                arguments=kwargs
            )
            
            if isinstance(result, dict):
                return json.dumps(result, ensure_ascii=False)
            else:
                return str(result)
                
        except Exception as e:
            logger.error(f"MCP工具执行失败: {e}")
            return f"错误: {str(e)}"


def create_mcp_tool(
    name: str,
    description: str,
    mcp_server: str,
    input_schema: Dict[str, Any]
) -> MCPToolAdapter:
    """
    创建MCP工具
    
    Args:
        name: 工具名称
        description: 工具描述
        mcp_server: MCP服务器名称
        input_schema: 输入Schema
    
    Returns:
        MCP工具实例
    """
    return MCPToolAdapter(
        name=name,
        description=description,
        mcp_server=mcp_server,
        input_schema=input_schema
    )


def register_mcp_tools_to_registry():
    """
    将MCP工具注册到框架工具注册表
    
    这样MCP工具就可以像普通工具一样被Agent使用
    """
    from agent_framework.core.tools.registry import registry
    from agent_framework.core.mcp.manager import mcp_manager
    
    # 获取所有MCP工具
    tools = mcp_manager.list_tools()
    
    for tool_info in tools:
        tool = create_mcp_tool(
            name=tool_info["name"],
            description=tool_info["description"],
            mcp_server=tool_info.get("mcp_server", ""),
            input_schema=tool_info["input_schema"]
        )
        
        # 注册到工具注册表
        registry.register(tool, category="mcp")
        logger.info(f"注册MCP工具到注册表: {tool_info['name']}")


import json
