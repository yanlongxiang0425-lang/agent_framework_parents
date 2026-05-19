"""
Agent节点定义模块
定义LangGraph工作流中的节点函数
"""
from typing import Any, Callable, Dict, List, Optional
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_core.tools import BaseTool

from agent_framework.config.settings import settings
from agent_framework.core.agents.state import AgentState
from agent_framework.core.llm.llm_factory import get_llm


def create_llm_node(
    llm_provider: Optional[str] = None,
    system_prompt: Optional[str] = None,
    **llm_kwargs
) -> Callable[[AgentState], AgentState]:
    """创建LLM调用节点"""
    llm = get_llm(provider=llm_provider or settings.default_llm_provider, **llm_kwargs)
    
    async def llm_node(state: AgentState) -> AgentState:
        messages = state["messages"]
        
        if system_prompt and (not messages or not isinstance(messages[0], SystemMessage)):
            messages = [SystemMessage(content=system_prompt)] + list(messages)
        
        model = llm.get_model()
        response = await model.ainvoke(messages)
        
        return {
            **state,
            "messages": [response],
            "current_step": "llm_response"
        }
    
    return llm_node


def create_tool_node(
    tools: List[BaseTool],
    max_iterations: int = 5
) -> Callable[[AgentState], AgentState]:
    """创建工具调用节点"""
    tool_map = {tool.name: tool for tool in tools}
    
    async def tool_node(state: AgentState) -> AgentState:
        messages = state["messages"]
        tool_calls = []
        
        last_message = messages[-1] if messages else None
        if last_message and hasattr(last_message, "tool_calls"):
            for tool_call in last_message.tool_calls:
                tool_name = tool_call["name"]
                tool_args = tool_call["args"]
                
                if tool_name in tool_map:
                    tool = tool_map[tool_name]
                    try:
                        result = await tool.ainvoke(tool_args)
                        tool_calls.append({
                            "name": tool_name,
                            "args": tool_args,
                            "result": result,
                            "status": "success"
                        })
                    except Exception as e:
                        tool_calls.append({
                            "name": tool_name,
                            "args": tool_args,
                            "result": str(e),
                            "status": "error"
                        })
        
        return {
            **state,
            "tool_calls": tool_calls,
            "current_step": "tool_execution"
        }
    
    return tool_node


def create_router_node(
    routes: Dict[str, Callable[[AgentState], str]]
) -> Callable[[AgentState], str]:
    """创建路由节点"""
    def router(state: AgentState) -> str:
        for route_name, condition_fn in routes.items():
            if condition_fn(state):
                return route_name
        return "default"
    
    return router


def should_continue(state: AgentState) -> str:
    """判断是否继续执行"""
    messages = state["messages"]
    iteration_count = state.get("iteration_count", 0)
    max_iterations = state.get("max_iterations", 10)
    
    if iteration_count >= max_iterations:
        return "end"
    
    if messages and hasattr(messages[-1], "tool_calls") and messages[-1].tool_calls:
        return "tools"
    
    return "end"

