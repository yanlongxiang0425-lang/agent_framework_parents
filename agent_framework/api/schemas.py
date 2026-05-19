"""
API模型模块
定义请求和响应模型
"""
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from datetime import datetime


# ============ 请求模型 ============

class ChatRequest(BaseModel):
    """聊天请求"""
    message: str = Field(description="用户消息")
    session_id: Optional[str] = Field(default=None, description="会话ID")
    user_id: Optional[str] = Field(default=None, description="用户ID")
    context: Optional[Dict[str, Any]] = Field(default=None, description="上下文")


class AgentExecuteRequest(BaseModel):
    """Agent执行请求"""
    task: str = Field(description="任务描述")
    agent_type: str = Field(default="conversational", description="Agent类型")
    session_id: Optional[str] = Field(default=None, description="会话ID")
    config: Optional[Dict[str, Any]] = Field(default=None, description="配置参数")


class VectorSearchRequest(BaseModel):
    """向量搜索请求"""
    query: str = Field(description="查询文本")
    top_k: int = Field(default=5, description="返回数量")
    filter_metadata: Optional[Dict[str, Any]] = Field(default=None, description="元数据过滤")


class AddDocumentRequest(BaseModel):
    """添加文档请求"""
    documents: List[Dict[str, Any]] = Field(description="文档列表")


# ============ 响应模型 ============

class ChatResponse(BaseModel):
    """聊天响应"""
    response: str = Field(description="回复内容")
    session_id: str = Field(description="会话ID")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="创建时间")


class AgentExecuteResponse(BaseModel):
    """Agent执行响应"""
    result: Any = Field(description="执行结果")
    session_id: str = Field(description="会话ID")
    status: str = Field(description="执行状态")
    steps: Optional[List[Dict[str, Any]]] = Field(default=None, description="执行步骤")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="创建时间")


class VectorSearchResponse(BaseModel):
    """向量搜索响应"""
    documents: List[Dict[str, Any]] = Field(description="文档列表")
    query: str = Field(description="查询文本")
    total: int = Field(description="总数")


class ToolListResponse(BaseModel):
    """工具列表响应"""
    tools: List[Dict[str, Any]] = Field(description="工具列表")
    total: int = Field(description="总数")


class HealthResponse(BaseModel):
    """健康检查响应"""
    status: str = Field(description="状态")
    version: str = Field(description="版本")
    services: Dict[str, bool] = Field(description="服务状态")


class ErrorResponse(BaseModel):
    """错误响应"""
    error: str = Field(description="错误信息")
    detail: Optional[str] = Field(default=None, description="详细信息")
    code: Optional[str] = Field(default=None, description="错误码")


# ============ 会话模型 ============

class SessionInfo(BaseModel):
    """会话信息"""
    session_id: str = Field(description="会话ID")
    user_id: Optional[str] = Field(default=None, description="用户ID")
    created_at: datetime = Field(description="创建时间")
    message_count: int = Field(default=0, description="消息数量")
    metadata: Optional[Dict[str, Any]] = Field(default=None, description="元数据")


class MessageInfo(BaseModel):
    """消息信息"""
    role: str = Field(description="角色")
    content: str = Field(description="内容")
    created_at: datetime = Field(description="创建时间")

