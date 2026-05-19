"""
Skill Executor模块
执行技能并返回结果
"""
from typing import Dict, Any, Optional
import asyncio

from agent_framework.core.skills.manager import Skill, skill_manager
from agent_framework.config.logging_config import get_logger

logger = get_logger(__name__)


class SkillExecutor:
    """
    技能执行器
    
    功能：
    1. 执行技能处理函数
    2. 支持同步和异步执行
    3. 错误处理和日志记录
    """
    
    @staticmethod
    async def execute(skill: Skill, **kwargs) -> Dict[str, Any]:
        """
        执行技能
        
        Args:
            skill: 技能对象
            **kwargs: 技能参数
        
        Returns:
            执行结果
        """
        try:
            logger.info(f"执行技能: {skill.name}")
            
            # 检查技能是否启用
            if not skill.enabled:
                return {
                    "success": False,
                    "error": f"技能 {skill.name} 已禁用"
                }
            
            # 执行处理函数
            result = skill.handler(**kwargs)
            
            # 处理异步结果
            if asyncio.iscoroutine(result):
                result = await result
            
            logger.info(f"技能执行成功: {skill.name}")
            
            return {
                "success": True,
                "result": result
            }
        
        except Exception as e:
            logger.error(f"技能执行失败 {skill.name}: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    @staticmethod
    async def execute_by_name(skill_name: str, **kwargs) -> Dict[str, Any]:
        """
        按名称执行技能
        
        Args:
            skill_name: 技能名称
            **kwargs: 技能参数
        
        Returns:
            执行结果
        """
        skill = skill_manager.get(skill_name)
        
        if not skill:
            logger.error(f"技能未找到: {skill_name}")
            return {
                "success": False,
                "error": f"技能 {skill_name} 未找到"
            }
        
        return await SkillExecutor.execute(skill, **kwargs)
    
    @staticmethod
    async def execute_by_query(query: str, **kwargs) -> Dict[str, Any]:
        """
        根据查询匹配并执行技能
        
        Args:
            query: 用户查询
            **kwargs: 技能参数
        
        Returns:
            执行结果
        """
        # 匹配技能
        skill = skill_manager.match(query)
        
        if not skill:
            logger.warning(f"未找到匹配的技能: {query}")
            return {
                "success": False,
                "error": "未找到匹配的技能"
            }
        
        logger.info(f"查询 '{query}' 匹配到技能: {skill.name}")
        
        # 添加查询到参数
        kwargs["query"] = query
        
        return await SkillExecutor.execute(skill, **kwargs)
