"""
预定义工作流模块
提供常用的Agent工作流模板（LangGraph 1.2.x）
"""
from typing import List, Optional

from langchain_core.messages import SystemMessage
from langgraph.graph import StateGraph, START, END
from langgraph.prebuilt import ToolNode, tools_condition

from agent_framework.config.settings import settings
from agent_framework.core.agents.state import AgentState, ToolAgentState
from agent_framework.core.agents.nodes import create_llm_node
from agent_framework.core.workflows.base import BaseWorkflow
from agent_framework.core.llm.llm_factory import get_llm


class ConversationalWorkflow(BaseWorkflow):
    """对话型Agent工作流"""

    def __init__(
        self,
        system_prompt: Optional[str] = None,
        llm_provider: Optional[str] = None,
        **kwargs
    ):
        super().__init__(state_class=AgentState, **kwargs)
        self.system_prompt = system_prompt
        self.llm_provider = llm_provider or settings.default_llm_provider

    def build_graph(self) -> StateGraph:
        graph = StateGraph(self.state_class)

        llm_node = create_llm_node(
            llm_provider=self.llm_provider,
            system_prompt=self.system_prompt,
        )

        graph.add_node("agent", llm_node)
        graph.add_edge(START, "agent")
        graph.add_edge("agent", END)

        return graph


class ToolAgentWorkflow(BaseWorkflow):
    """工具调用Agent工作流"""

    def __init__(
        self,
        tools: List,
        system_prompt: Optional[str] = None,
        llm_provider: Optional[str] = None,
        max_iterations: Optional[int] = None,
        **kwargs
    ):
        super().__init__(state_class=ToolAgentState, **kwargs)
        self.tools = tools
        self.system_prompt = system_prompt
        self.llm_provider = llm_provider or settings.default_llm_provider
        self.max_iterations = max_iterations or settings.agent_max_iterations

    def build_graph(self) -> StateGraph:
        graph = StateGraph(self.state_class)
        llm = get_llm(provider=self.llm_provider)

        async def agent_node(state: ToolAgentState) -> ToolAgentState:
            messages = list(state["messages"])

            if self.system_prompt and (
                not messages or not isinstance(messages[0], SystemMessage)
            ):
                messages = [SystemMessage(content=self.system_prompt)] + messages

            model = llm.get_model().bind_tools(self.tools)
            response = await model.ainvoke(messages)

            return {
                "messages": [response],
                "iteration_count": state.get("iteration_count", 0) + 1,
                "current_step": "agent",
            }

        def route_tools(state: ToolAgentState) -> str:
            if state.get("iteration_count", 0) >= self.max_iterations:
                return END
            return tools_condition(state)

        graph.add_node("agent", agent_node)
        graph.add_node("tools", ToolNode(self.tools))
        graph.add_edge(START, "agent")
        graph.add_conditional_edges("agent", route_tools)
        graph.add_edge("tools", "agent")

        return graph


class ReActWorkflow(BaseWorkflow):
    """ReAct风格Agent工作流"""

    def __init__(
        self,
        tools: List,
        llm_provider: Optional[str] = None,
        max_iterations: Optional[int] = None,
        **kwargs
    ):
        super().__init__(state_class=AgentState, **kwargs)
        self.tools = tools
        self.llm_provider = llm_provider or settings.default_llm_provider
        self.max_iterations = max_iterations or settings.agent_max_iterations

    def build_graph(self) -> StateGraph:
        graph = StateGraph(self.state_class)

        reasoning_prompt = (
            "你是一个智能助手，使用 ReAct 方法解决问题：\n"
            "1. Thought: 思考下一步\n"
            "2. Action: 选择工具与参数\n"
            "3. Observation: 观察工具结果\n"
            "4. 重复直到得出最终答案\n\n"
            "可用工具：\n"
            + "\n".join(f"- {t.name}: {t.description}" for t in self.tools)
        )

        llm_node = create_llm_node(
            llm_provider=self.llm_provider,
            system_prompt=reasoning_prompt,
        )

        async def reasoning_node(state: AgentState) -> AgentState:
            result = await llm_node(state)
            return {
                **result,
                "iteration_count": state.get("iteration_count", 0) + 1,
                "current_step": "reasoning",
            }

        def route_action(state: AgentState) -> str:
            if state.get("iteration_count", 0) >= self.max_iterations:
                return END
            return tools_condition(state)

        graph.add_node("reasoning", reasoning_node)
        graph.add_node("action", ToolNode(self.tools))
        graph.add_edge(START, "reasoning")
        graph.add_conditional_edges("reasoning", route_action)
        graph.add_edge("action", "reasoning")

        return graph
