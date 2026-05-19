"""
扩展模块API路由
提供MCP和Skill的统一管理接口
"""
from fastapi import APIRouter, HTTPException, Form
from typing import Optional, List, Dict, Any

from agent_framework.core.mcp.manager import mcp_manager
from agent_framework.core.skills.manager import skill_manager
from agent_framework.core.skills.executor import SkillExecutor
from agent_framework.config.logging_config import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/extensions", tags=["扩展模块"])


# ============ MCP服务器管理接口 ============

@router.get("/mcp/servers")
async def list_mcp_servers():
    """
    列出所有MCP服务器
    
    Returns:
        服务器列表
    """
    servers = mcp_manager.list_servers()
    return {
        "total": len(servers),
        "servers": servers
    }


@router.post("/mcp/servers/register")
async def register_mcp_server(
    name: str = Form(..., description="服务器名称"),
    command: str = Form(..., description="启动命令"),
    args: str = Form("[]", description="命令参数(JSON数组)"),
    env: Optional[str] = Form(None, description="环境变量(JSON对象)"),
    enabled: bool = Form(True, description="是否启用")
):
    """
    注册MCP服务器
    
    Args:
        name: 服务器名称
        command: 启动命令
        args: 命令参数
        env: 环境变量
        enabled: 是否启用
    
    Returns:
        注册结果
    """
    try:
        import json
        args_list = json.loads(args) if isinstance(args, str) else args
        env_dict = json.loads(env) if env else None
        
        mcp_manager.register_server(
            name=name,
            command=command,
            args=args_list,
            env=env_dict,
            enabled=enabled
        )
        
        return {
            "message": "MCP服务器注册成功",
            "name": name
        }
    
    except Exception as e:
        logger.error(f"注册MCP服务器失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/mcp/servers/{server_name}/connect")
async def connect_mcp_server(server_name: str):
    """
    连接到MCP服务器
    
    Args:
        server_name: 服务器名称
    
    Returns:
        连接结果
    """
    try:
        success = await mcp_manager.connect(server_name)
        
        if success:
            return {
                "message": "连接成功",
                "server_name": server_name
            }
        else:
            raise HTTPException(
                status_code=500,
                detail=f"连接失败: {server_name}"
            )
    
    except Exception as e:
        logger.error(f"连接MCP服务器失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/mcp/servers/{server_name}/disconnect")
async def disconnect_mcp_server(server_name: str):
    """
    断开MCP服务器连接
    
    Args:
        server_name: 服务器名称
    
    Returns:
        断开结果
    """
    try:
        success = await mcp_manager.disconnect(server_name)
        
        return {
            "message": "断开连接成功" if success else "断开连接失败",
            "server_name": server_name
        }
    
    except Exception as e:
        logger.error(f"断开MCP服务器连接失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/mcp/tools")
async def list_mcp_tools():
    """
    列出所有MCP工具
    
    Returns:
        工具列表
    """
    tools = mcp_manager.list_tools()
    return {
        "total": len(tools),
        "tools": tools
    }


@router.post("/mcp/tools/{tool_name}/call")
async def call_mcp_tool(
    tool_name: str,
    arguments: str = Form("{}", description="工具参数(JSON对象)")
):
    """
    调用MCP工具
    
    Args:
        tool_name: 工具名称
        arguments: 工具参数
    
    Returns:
        调用结果
    """
    try:
        import json
        args_dict = json.loads(arguments) if isinstance(arguments, str) else arguments
        
        result = await mcp_manager.call_tool(tool_name, args_dict)
        
        return {
            "message": "工具调用成功",
            "tool_name": tool_name,
            "result": result
        }
    
    except Exception as e:
        logger.error(f"调用MCP工具失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============ Skill技能管理接口 ============

@router.get("/skills")
async def list_skills(
    category: Optional[str] = None
):
    """
    列出所有技能
    
    Args:
        category: 可选的分类过滤
    
    Returns:
        技能列表
    """
    if category:
        skills = skill_manager.list_by_category(category)
    else:
        skills = skill_manager.list_all()
    
    return {
        "total": len(skills),
        "skills": skills
    }


@router.post("/skills/register")
async def register_skill(
    name: str = Form(..., description="技能名称"),
    description: str = Form(..., description="技能描述"),
    trigger_keywords: str = Form(..., description="触发关键词(JSON数组)"),
    category: str = Form("general", description="分类"),
    priority: int = Form(0, description="优先级"),
    enabled: bool = Form(True, description="是否启用")
):
    """
    注册技能（仅注册元数据，处理函数需要单独实现）
    
    Args:
        name: 技能名称
        description: 技能描述
        trigger_keywords: 触发关键词
        category: 分类
        priority: 优先级
        enabled: 是否启用
    
    Returns:
        注册结果
    """
    try:
        import json
        keywords = json.loads(trigger_keywords) if isinstance(trigger_keywords, str) else trigger_keywords
        
        # 创建一个占位处理函数
        def placeholder_handler(**kwargs):
            return {"message": f"技能 {name} 已触发，但未实现具体处理逻辑"}
        
        skill_manager.register(
            name=name,
            description=description,
            trigger_keywords=keywords,
            handler=placeholder_handler,
            category=category,
            priority=priority,
            enabled=enabled
        )
        
        return {
            "message": "技能注册成功",
            "name": name
        }
    
    except Exception as e:
        logger.error(f"注册技能失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/skills/{skill_name}/unregister")
async def unregister_skill(skill_name: str):
    """
    注销技能
    
    Args:
        skill_name: 技能名称
    
    Returns:
        注销结果
    """
    try:
        success = skill_manager.unregister(skill_name)
        
        if success:
            return {
                "message": "技能注销成功",
                "name": skill_name
            }
        else:
            raise HTTPException(
                status_code=404,
                detail=f"技能未找到: {skill_name}"
            )
    
    except Exception as e:
        logger.error(f"注销技能失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/skills/match")
async def match_skill(
    query: str = Form(..., description="用户查询")
):
    """
    根据查询匹配技能
    
    Args:
        query: 用户查询
    
    Returns:
        匹配的技能
    """
    try:
        skill = skill_manager.match(query)
        
        if skill:
            return {
                "matched": True,
                "skill": {
                    "name": skill.name,
                    "description": skill.description,
                    "category": skill.category,
                    "priority": skill.priority
                }
            }
        else:
            return {
                "matched": False,
                "message": "未找到匹配的技能"
            }
    
    except Exception as e:
        logger.error(f"匹配技能失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/skills/execute")
async def execute_skill(
    skill_name: Optional[str] = Form(None, description="技能名称"),
    query: Optional[str] = Form(None, description="用户查询"),
    arguments: str = Form("{}", description="技能参数(JSON对象)")
):
    """
    执行技能
    
    Args:
        skill_name: 技能名称（与query二选一）
        query: 用户查询（与skill_name二选一）
        arguments: 技能参数
    
    Returns:
        执行结果
    """
    try:
        import json
        args_dict = json.loads(arguments) if isinstance(arguments, str) else arguments
        
        if skill_name:
            result = await SkillExecutor.execute_by_name(skill_name, **args_dict)
        elif query:
            result = await SkillExecutor.execute_by_query(query, **args_dict)
        else:
            raise HTTPException(
                status_code=400,
                detail="必须提供skill_name或query参数"
            )
        
        return result
    
    except Exception as e:
        logger.error(f"执行技能失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/skills/categories")
async def list_skill_categories():
    """
    列出所有技能分类
    
    Returns:
        分类列表
    """
    skills = skill_manager.list_all()
    categories = {}
    
    for skill in skills:
        cat = skill["category"]
        if cat not in categories:
            categories[cat] = 0
        categories[cat] += 1
    
    return {
        "total": len(categories),
        "categories": categories
    }
