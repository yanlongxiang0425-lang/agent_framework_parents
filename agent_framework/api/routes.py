"""
API路由模块
定义FastAPI路由端点
"""
from typing import Optional
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import StreamingResponse
import uuid
import json

from agent_framework.api.schemas import (
    ChatRequest, ChatResponse,
    AgentExecuteRequest, AgentExecuteResponse,
    VectorSearchRequest, VectorSearchResponse,
    ToolListResponse, HealthResponse
)
from agent_framework.core.agents.utils import build_agent_state
from agent_framework.core.workflows.presets import (
    ConversationalWorkflow,
    ToolAgentWorkflow,
    ReActWorkflow
)
from agent_framework.core.tools.registry import registry
from agent_framework.db.cache import redis_cache, SessionStore
from agent_framework.db.vector_store import vector_store, reranker
from agent_framework.config.settings import settings
from agent_framework.config.logging_config import get_logger
from agent_framework.api.material_classification_routes import router as material_classification_router

logger = get_logger(__name__)

router = APIRouter()
router.include_router(material_classification_router)


# ============ 健康检查 ============

@router.get("/health", response_model=HealthResponse)
async def health_check():
    """健康检查"""
    services = {
        "database": await check_database(),
        "redis": await check_redis(),
    }
    
    return HealthResponse(
        status="healthy" if all(services.values()) else "degraded",
        version=settings.app_version,
        services=services
    )


async def check_database() -> bool:
    """检查数据库连接"""
    try:
        from agent_framework.db.database import db_manager
        return await db_manager.test_connection()
    except:
        return False


async def check_redis() -> bool:
    """检查Redis连接"""
    try:
        return await redis_cache.test_connection()
    except:
        return False


# ============ 聊天接口 ============

@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """对话接口"""
    try:
        session_id = request.session_id or str(uuid.uuid4())
        session_store = SessionStore(session_id)
        
        workflow = ConversationalWorkflow(
            system_prompt=settings.default_chat_system_prompt,
            llm_provider=settings.default_llm_provider,
        )
        
        result = await workflow.ainvoke(
            build_agent_state(request.message),
            thread_id=session_id
        )
        
        response_text = result["messages"][-1].content if result["messages"] else ""
        
        await session_store.add_message("user", request.message)
        await session_store.add_message("assistant", response_text)
        
        return ChatResponse(
            response=response_text,
            session_id=session_id
        )
    
    except Exception as e:
        logger.error(f"Chat error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============ Agent执行接口 ============

@router.post("/agent/execute", response_model=AgentExecuteResponse)
async def execute_agent(request: AgentExecuteRequest):
    """执行Agent任务"""
    try:
        session_id = request.session_id or str(uuid.uuid4())
        
        if request.agent_type == "tool":
            workflow = ToolAgentWorkflow(
                tools=registry.get_all(),
                max_iterations=(
                    request.config.get("max_iterations", settings.agent_max_iterations)
                    if request.config
                    else settings.agent_max_iterations
                ),
                llm_provider=settings.default_llm_provider,
            )
        elif request.agent_type == "react":
            workflow = ReActWorkflow(
                tools=registry.get_all(),
                max_iterations=(
                    request.config.get("max_iterations", settings.agent_max_iterations)
                    if request.config
                    else settings.agent_max_iterations
                ),
                llm_provider=settings.default_llm_provider,
            )
        else:
            workflow = ConversationalWorkflow(
                system_prompt=settings.default_chat_system_prompt,
                llm_provider=settings.default_llm_provider,
            )
        
        result = await workflow.ainvoke(
            build_agent_state(request.task),
            thread_id=session_id
        )
        
        return AgentExecuteResponse(
            result=result,
            session_id=session_id,
            status="success"
        )
    
    except Exception as e:
        logger.error(f"Agent execution error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============ 向量搜索接口 ============

@router.post("/vector/search", response_model=VectorSearchResponse)
async def vector_search(request: VectorSearchRequest):
    """向量搜索"""
    try:
        await vector_store.initialize()
        
        documents = await vector_store.similarity_search(
            query=request.query,
            k=request.top_k * 2,
            filter_metadata=request.filter_metadata
        )
        
        if documents and request.top_k > 1:
            await reranker.initialize()
            documents = reranker.rerank(
                query=request.query,
                documents=documents,
                top_k=request.top_k
            )
        
        return VectorSearchResponse(
            documents=documents[:request.top_k],
            query=request.query,
            total=len(documents)
        )
    
    except Exception as e:
        logger.error(f"Vector search error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============ 工具管理接口 ============

@router.get("/tools", response_model=ToolListResponse)
async def list_tools(category: Optional[str] = Query(None, description="工具分类")):
    """获取工具列表"""
    try:
        if category:
            tools = registry.get_by_category(category)
        else:
            tools = registry.get_all()
        
        tool_list = [
            {
                "name": t.name,
                "description": t.description,
                "args_schema": t.args_schema.model_json_schema() if t.args_schema else None
            }
            for t in tools
        ]
        
        return ToolListResponse(
            tools=tool_list,
            total=len(tool_list)
        )
    
    except Exception as e:
        logger.error(f"List tools error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/tools/categories")
async def list_categories():
    """获取工具分类列表"""
    return {"categories": registry.get_categories()}


# ============ 会话管理接口 ============

@router.get("/sessions/{session_id}")
async def get_session(session_id: str):
    """获取会话信息"""
    try:
        session_store = SessionStore(session_id)
        messages = await session_store.get_messages()
        context = await session_store.get_context()
        
        return {
            "session_id": session_id,
            "messages": messages,
            "context": context
        }
    
    except Exception as e:
        logger.error(f"Get session error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/sessions/{session_id}")
async def delete_session(session_id: str):
    """删除会话"""
    try:
        session_store = SessionStore(session_id)
        await session_store.clear()
        return {"message": "Session deleted", "session_id": session_id}
    
    except Exception as e:
        logger.error(f"Delete session error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============ 流式响应接口 ============

@router.post("/chat/stream")
async def chat_stream(request: ChatRequest):
    """流式对话"""
    session_id = request.session_id or str(uuid.uuid4())
    
    async def generate():
        try:
            workflow = ConversationalWorkflow(
                system_prompt=settings.default_chat_system_prompt,
                llm_provider=settings.default_llm_provider,
            )

            async for event in workflow.astream(
                build_agent_state(request.message),
                thread_id=session_id
            ):
                yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
            
            yield "data: [DONE]\n\n"
        
        except Exception as e:
            yield f"data: {json.dumps({'error': str(e)})}\n\n"
    
    return StreamingResponse(
        generate(),
        media_type="text/event-stream"
    )

