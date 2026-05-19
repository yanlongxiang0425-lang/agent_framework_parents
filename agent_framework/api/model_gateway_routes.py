"""
Model Gateway API路由
提供模型配置查看、测试等接口
"""
from fastapi import APIRouter, HTTPException, Form

from agent_framework.config.settings import settings
from agent_framework.config.logging_config import get_logger
from agent_framework.core.model_gateway import get_gateway, TaskType

logger = get_logger(__name__)

router = APIRouter(prefix="/model-gateway", tags=["模型网关"])


@router.get("/config")
async def get_model_config():
    """
    获取当前模型配置
    
    Returns:
        当前配置信息
    """
    try:
        gateway = get_gateway()
        config = gateway.get_current_config()
        
        return {
            "message": "获取模型配置成功",
            **config
        }
    except Exception as e:
        logger.error(f"获取模型配置失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/task-types")
async def get_task_types():
    """
    获取支持的任务类型列表
    
    Returns:
        任务类型列表
    """
    gateway = get_gateway()
    task_types = [
        {
            "type": task_type.value,
            "model": settings.get_gateway_model_name(task_type.value),
            "description": gateway._get_task_description(task_type),
        }
        for task_type in TaskType
    ]
    
    return {
        "total": len(task_types),
        "task_types": task_types
    }


@router.post("/test")
async def test_model(
    task_type: str = Form(..., description="任务类型: router/main/embedding/rerank"),
    test_message: str = Form("你好，这是一个测试消息", description="测试消息")
):
    """
    测试指定任务类型的模型
    
    Args:
        task_type: 任务类型
        test_message: 测试消息
    
    Returns:
        测试结果
    """
    try:
        # 验证任务类型
        try:
            task = TaskType(task_type)
        except ValueError:
            raise HTTPException(
                status_code=400,
                detail=f"不支持的任务类型: {task_type}，支持: router, main, embedding, rerank"
            )
        
        gateway = get_gateway()
        model = gateway.get_model(task)
        
        # 测试调用
        from langchain_core.messages import HumanMessage
        
        response = await model.ainvoke([HumanMessage(content=test_message)])
        
        return {
            "message": "模型测试成功",
            "task_type": task_type,
            "test_input": test_message,
            "test_output": response.content,
            "model_name": model.model_name
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"模型测试失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/health")
async def health_check():
    """
    健康检查
    
    Returns:
        健康状态
    """
    try:
        gateway = get_gateway()
        config = gateway.get_current_config()
        
        return {
            "status": "healthy",
            "models_configured": len(config["models"])
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "error": str(e)
        }
