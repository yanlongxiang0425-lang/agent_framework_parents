"""
Agent状态定义模块
使用LangGraph的TypedDict定义Agent状态
"""
from typing import Annotated, Any, Dict, List, Optional, TypedDict

from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages
from typing_extensions import NotRequired


class AgentState(TypedDict):
    """Agent状态基类"""
    messages: Annotated[List[BaseMessage], add_messages]
    current_step: NotRequired[str]
    tool_calls: NotRequired[List[Dict[str, Any]]]
    context: NotRequired[Dict[str, Any]]
    metadata: NotRequired[Dict[str, Any]]
    iteration_count: NotRequired[int]


class ConversationalAgentState(AgentState):
    """对话型Agent状态"""
    session_id: str
    user_id: str
    intent: Optional[str]
    entities: Dict[str, Any]


class RAGAgentState(AgentState):
    """RAG Agent状态"""
    query: str
    documents: List[Dict[str, Any]]
    ranked_documents: List[Dict[str, Any]]
    answer: Optional[str]
    sources: List[Dict[str, Any]]


class MultiStepAgentState(AgentState):
    """多步骤Agent状态"""
    task: str
    steps: List[Dict[str, Any]]
    current_step_index: int
    step_results: List[Dict[str, Any]]
    final_result: Optional[Any]


class ToolAgentState(AgentState):
    """工具调用Agent状态"""
    available_tools: NotRequired[List[str]]
    selected_tools: NotRequired[List[str]]
    tool_outputs: NotRequired[Dict[str, Any]]
    iteration_count: NotRequired[int]

