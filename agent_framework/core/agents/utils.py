"""
Agent 工具函数
LangChain 1.x / LangGraph 1.x 消息与状态辅助
"""
from typing import Any, Dict, List, Union

from langchain_core.messages import (
    AIMessage,
    BaseMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage,
)


def normalize_messages(
    messages: Union[str, Dict[str, Any], BaseMessage, List[Union[str, Dict[str, Any], BaseMessage]]],
) -> List[BaseMessage]:
    """将 API 入参转换为 LangChain Message 列表。"""
    if isinstance(messages, str):
        return [HumanMessage(content=messages)]

    if isinstance(messages, BaseMessage):
        return [messages]

    if isinstance(messages, dict):
        messages = [messages]

    result: List[BaseMessage] = []
    for item in messages:
        if isinstance(item, BaseMessage):
            result.append(item)
            continue

        if isinstance(item, str):
            result.append(HumanMessage(content=item))
            continue

        if not isinstance(item, dict):
            raise TypeError(f"不支持的消息类型: {type(item)}")

        role = item.get("role", "user")
        content = item.get("content", "")
        if role == "user":
            result.append(HumanMessage(content=content))
        elif role == "assistant":
            result.append(AIMessage(content=content))
        elif role == "system":
            result.append(SystemMessage(content=content))
        elif role == "tool":
            result.append(
                ToolMessage(
                    content=content,
                    tool_call_id=item.get("tool_call_id", ""),
                )
            )
        else:
            result.append(HumanMessage(content=content))

    return result


def build_agent_state(
    messages: Union[str, Dict[str, Any], BaseMessage, List[Any]],
    **extra: Any,
) -> Dict[str, Any]:
    """构建 LangGraph 初始状态，补齐 TypedDict 所需字段。"""
    state: Dict[str, Any] = {
        "messages": normalize_messages(messages),
        "current_step": "",
        "tool_calls": [],
        "context": {},
        "metadata": {},
    }
    state.update(extra)
    return state
