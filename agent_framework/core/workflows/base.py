"""
工作流基类模块
基于 LangGraph 的 Agent 工作流抽象，并提供通用 DAG Pipeline 底座。
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from time import perf_counter
from typing import Any, Callable, Dict, List, MutableMapping, Optional, Set, Type

try:
    from langchain_core.runnables import Runnable
except ImportError:  # pragma: no cover - only used in minimal offline validation envs.
    Runnable = Any  # type: ignore

try:
    from langgraph.graph import END, StateGraph
    from langgraph.checkpoint.base import BaseCheckpointSaver
    from langgraph.checkpoint.memory import MemorySaver
except ImportError:  # pragma: no cover - requirements include LangGraph for production.
    END = "__end__"  # type: ignore
    StateGraph = None  # type: ignore
    BaseCheckpointSaver = Any  # type: ignore

    class MemorySaver:  # type: ignore
        pass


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
        if StateGraph is None:
            raise ImportError("LangGraph is required to compile BaseWorkflow graphs")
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


@dataclass(frozen=True)
class PipelineNodeSpec:
    """A reusable DAG node definition for enterprise agent pipelines."""

    name: str
    handler: Callable[[MutableMapping[str, Any]], Dict[str, Any]]
    description: str = ""


@dataclass
class PipelineStepTrace:
    """Execution trace for one pipeline node."""

    node: str
    status: str
    duration_ms: float
    description: str = ""
    error: str = ""


@dataclass
class PipelineRunResult:
    """Normalized result returned by BaseDAGPipeline."""

    state: Dict[str, Any]
    steps: List[PipelineStepTrace] = field(default_factory=list)
    requires_human_intervention: bool = False
    intervention_reasons: List[str] = field(default_factory=list)
    metrics: Dict[str, Any] = field(default_factory=dict)


class BaseDAGPipeline(ABC):
    """通用企业级 Agent DAG Pipeline 基类。

    业务 Agent 只需要声明节点、边和人工介入判断逻辑；基类负责：
    - DAG 拓扑校验，避免循环依赖。
    - 节点顺序执行与状态传递。
    - 步骤 trace、耗时、失败信息和基础指标。
    - 人工介入信号收敛，便于 API/CLI/UI 统一提示。

    生产环境可以继续使用 LangGraph 的 StateGraph；离线验证或极简环境中，
    本类仍可通过内置 DAG executor 保持可测、可运行。
    """

    pipeline_name = "base_dag_pipeline"

    def __init__(self) -> None:
        self._pipeline_nodes: Dict[str, PipelineNodeSpec] = {}
        self._pipeline_edges: List[tuple[str, str]] = []
        self._entrypoint: Optional[str] = None
        self._compiled = False

    @abstractmethod
    def build_pipeline(self) -> None:
        """Register pipeline nodes and edges."""

    def add_pipeline_node(
        self,
        name: str,
        handler: Callable[[MutableMapping[str, Any]], Dict[str, Any]],
        description: str = "",
    ) -> "BaseDAGPipeline":
        if name in self._pipeline_nodes:
            raise ValueError(f"pipeline node already exists: {name}")
        self._pipeline_nodes[name] = PipelineNodeSpec(
            name=name,
            handler=handler,
            description=description,
        )
        return self

    def add_pipeline_edge(self, source: str, target: str) -> "BaseDAGPipeline":
        self._pipeline_edges.append((source, target))
        return self

    def set_entrypoint(self, name: str) -> "BaseDAGPipeline":
        self._entrypoint = name
        return self

    def invoke(self, input_state: Dict[str, Any]) -> PipelineRunResult:
        self._ensure_compiled()
        order = self.execution_order()
        state: MutableMapping[str, Any] = dict(input_state)
        steps: List[PipelineStepTrace] = []

        for node_name in order:
            node = self._pipeline_nodes[node_name]
            started = perf_counter()
            try:
                updates = node.handler(state) or {}
                state.update(updates)
                steps.append(
                    PipelineStepTrace(
                        node=node.name,
                        status="success",
                        duration_ms=round((perf_counter() - started) * 1000, 3),
                        description=node.description,
                    )
                )
            except Exception as exc:
                steps.append(
                    PipelineStepTrace(
                        node=node.name,
                        status="error",
                        duration_ms=round((perf_counter() - started) * 1000, 3),
                        description=node.description,
                        error=str(exc),
                    )
                )
                state["pipeline_steps"] = [step.__dict__ for step in steps]
                raise

        intervention_reasons = self.evaluate_human_intervention(state)
        state["pipeline_steps"] = [step.__dict__ for step in steps]
        state["requires_human_intervention"] = bool(intervention_reasons)
        state["intervention_reasons"] = intervention_reasons

        return PipelineRunResult(
            state=dict(state),
            steps=steps,
            requires_human_intervention=bool(intervention_reasons),
            intervention_reasons=intervention_reasons,
            metrics=self.collect_metrics(state),
        )

    def execution_order(self) -> List[str]:
        self._ensure_compiled()
        incoming: Dict[str, Set[str]] = {name: set() for name in self._pipeline_nodes}
        outgoing: Dict[str, Set[str]] = {name: set() for name in self._pipeline_nodes}
        for source, target in self._pipeline_edges:
            incoming[target].add(source)
            outgoing[source].add(target)

        ready = [self._entrypoint] if self._entrypoint else []
        ready.extend(sorted(name for name, deps in incoming.items() if not deps and name not in ready))
        visited: List[str] = []

        while ready:
            node = ready.pop(0)
            if node in visited:
                continue
            visited.append(node)
            for target in sorted(outgoing[node]):
                if all(dep in visited for dep in incoming[target]):
                    ready.append(target)

        if len(visited) != len(self._pipeline_nodes):
            missing = sorted(set(self._pipeline_nodes) - set(visited))
            raise ValueError(f"pipeline contains unreachable or cyclic nodes: {missing}")
        return visited

    def evaluate_human_intervention(self, state: MutableMapping[str, Any]) -> List[str]:
        issues = state.get("issues") or []
        if not issues:
            return []
        return [f"{len(issues)} fields need manual review before final confirmation"]

    def collect_metrics(self, state: MutableMapping[str, Any]) -> Dict[str, Any]:
        return {
            "pipeline_name": self.pipeline_name,
            "pipeline_engine": "dag",
            "pipeline_steps": len(state.get("pipeline_steps", [])),
            "requires_human_intervention": bool(state.get("requires_human_intervention", False)),
        }

    def _ensure_compiled(self) -> None:
        if not self._compiled:
            self.build_pipeline()
            self._validate_pipeline()
            self._compiled = True

    def _validate_pipeline(self) -> None:
        if not self._pipeline_nodes:
            raise ValueError("pipeline has no nodes")
        if self._entrypoint and self._entrypoint not in self._pipeline_nodes:
            raise ValueError(f"entrypoint node not found: {self._entrypoint}")
        for source, target in self._pipeline_edges:
            if source not in self._pipeline_nodes:
                raise ValueError(f"edge source node not found: {source}")
            if target not in self._pipeline_nodes:
                raise ValueError(f"edge target node not found: {target}")
        self._assert_acyclic()

    def _assert_acyclic(self) -> None:
        visiting: Set[str] = set()
        visited: Set[str] = set()
        outgoing: Dict[str, List[str]] = {name: [] for name in self._pipeline_nodes}
        for source, target in self._pipeline_edges:
            outgoing[source].append(target)

        def visit(node: str) -> None:
            if node in visiting:
                raise ValueError(f"pipeline cycle detected at node: {node}")
            if node in visited:
                return
            visiting.add(node)
            for target in outgoing[node]:
                visit(target)
            visiting.remove(node)
            visited.add(node)

        for node_name in self._pipeline_nodes:
            visit(node_name)

