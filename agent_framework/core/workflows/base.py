"""
工作流基类模块
基于LangGraph的Agent工作流抽象
"""
from abc import ABC, abstractmethod
from typing import Any, Callable, Dict, List, Optional, Type
from langchain_core.runnables import Runnable
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver
from langgraph.checkpoint.base import BaseCheckpointSaver

from agent_framework.config.settings import settings


class BaseWorkflow(ABC):
    """工作流基类"""
    
    def __init__(
        self,
        state_class: Type,
        checkpoint_enabled: bool = True,
        checkpoint_saver: Optional[BaseCheckpointSaver] = None,
        **kwargs
    ):
        self.state_class = state_class
        self.checkpoint_enabled = checkpoint_enabled
        self.checkpoint_saver = checkpoint_saver or MemorySaver()
        self._graph: Optional[StateGraph] = None
        self._compiled_graph = None
        self._nodes: Dict[str, Callable] = {}
        self._edges: List[tuple] = []
        self._conditional_edges: List[tuple] = []
    
    @abstractmethod
    def build_graph(self) -> StateGraph:
        """构建工作流图"""
        pass
    
    def add_node(self, name: str, action: Callable) -> "BaseWorkflow":
        """添加节点"""
        self._nodes[name] = action
        return self
    
    def add_edge(self, source: str, target: str) -> "BaseWorkflow":
        """添加边"""
        self._edges.append((source, target))
        return self
    
    def add_conditional_edges(
        self,
        source: str,
        router: Callable,
        targets: Dict[str, str]
    ) -> "BaseWorkflow":
        """添加条件边"""
        self._conditional_edges.append((source, router, targets))
        return self
    
    def compile(self) -> Runnable:
        """编译工作流"""
        if self._compiled_graph is None:
            graph = self.build_graph()
            
            if self.checkpoint_enabled:
                self._compiled_graph = graph.compile(checkpointer=self.checkpoint_saver)
            else:
                self._compiled_graph = graph.compile()
        
        return self._compiled_graph
    
    async def ainvoke(
        self,
        input_state: Dict[str, Any],
        config: Optional[Dict[str, Any]] = None,
        thread_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """异步执行工作流"""
        graph = self.compile()
        
        if config is None:
            config = {}
        
        if thread_id and self.checkpoint_enabled:
            config["configurable"] = {"thread_id": thread_id}
        
        return await graph.ainvoke(input_state, config=config)
    
    def invoke(
        self,
        input_state: Dict[str, Any],
        config: Optional[Dict[str, Any]] = None,
        thread_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """同步执行工作流"""
        graph = self.compile()
        
        if config is None:
            config = {}
        
        if thread_id and self.checkpoint_enabled:
            config["configurable"] = {"thread_id": thread_id}
        
        return graph.invoke(input_state, config=config)
    
    async def astream(
        self,
        input_state: Dict[str, Any],
        config: Optional[Dict[str, Any]] = None,
        thread_id: Optional[str] = None
    ):
        """流式执行工作流"""
        graph = self.compile()
        
        if config is None:
            config = {}
        
        if thread_id and self.checkpoint_enabled:
            config["configurable"] = {"thread_id": thread_id}
        
        async for event in graph.astream(input_state, config=config):
            yield event
    
    def get_state(self, thread_id: str) -> Any:
        """获取指定线程的状态"""
        if not self.checkpoint_enabled:
            raise ValueError("Checkpoint未启用")
        
        graph = self.compile()
        config = {"configurable": {"thread_id": thread_id}}
        return graph.get_state(config)
    
    def get_state_history(self, thread_id: str):
        """获取状态历史"""
        if not self.checkpoint_enabled:
            raise ValueError("Checkpoint未启用")
        
        graph = self.compile()
        config = {"configurable": {"thread_id": thread_id}}
        return list(graph.get_state_history(config))

