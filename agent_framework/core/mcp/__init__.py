"""
MCP (Model Context Protocol) 模块
提供MCP服务器管理和工具调用能力
"""

from agent_framework.core.mcp.manager import MCPManager, MCPServer
from agent_framework.core.mcp.tools import MCPToolAdapter

__all__ = [
    "MCPManager",
    "MCPServer",
    "MCPToolAdapter"
]
