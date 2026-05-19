"""
Skill Manager模块
管理技能的注册、发现和执行
"""
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, field
from pathlib import Path
import json
import importlib.util

from agent_framework.config.logging_config import get_logger

logger = get_logger(__name__)


@dataclass
class Skill:
    """技能定义"""
    name: str
    description: str
    trigger_keywords: List[str]
    handler: Callable
    category: str = "general"
    priority: int = 0
    enabled: bool = True
    metadata: Dict[str, Any] = field(default_factory=dict)


class SkillManager:
    """
    技能管理器
    
    功能：
    1. 注册和管理技能
    2. 根据关键词匹配技能
    3. 动态加载技能模块
    """
    
    def __init__(self):
        self._skills: Dict[str, Skill] = {}
        self._categories: Dict[str, List[str]] = {}
    
    def register(
        self,
        name: str,
        description: str,
        trigger_keywords: List[str],
        handler: Callable,
        category: str = "general",
        priority: int = 0,
        enabled: bool = True,
        metadata: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        注册技能
        
        Args:
            name: 技能名称
            description: 技能描述
            trigger_keywords: 触发关键词
            handler: 处理函数
            category: 分类
            priority: 优先级（数字越大优先级越高）
            enabled: 是否启用
            metadata: 元数据
        """
        skill = Skill(
            name=name,
            description=description,
            trigger_keywords=trigger_keywords,
            handler=handler,
            category=category,
            priority=priority,
            enabled=enabled,
            metadata=metadata or {}
        )
        
        self._skills[name] = skill
        
        # 添加到分类
        if category not in self._categories:
            self._categories[category] = []
        self._categories[category].append(name)
        
        logger.info(f"注册技能: {name} (分类: {category}, 优先级: {priority})")
    
    def unregister(self, name: str) -> bool:
        """
        注销技能
        
        Args:
            name: 技能名称
        
        Returns:
            是否成功
        """
        if name not in self._skills:
            logger.warning(f"技能未找到: {name}")
            return False
        
        skill = self._skills[name]
        
        # 从分类中移除
        if skill.category in self._categories:
            self._categories[skill.category].remove(name)
        
        # 从技能列表中移除
        del self._skills[name]
        
        logger.info(f"注销技能: {name}")
        return True
    
    def match(self, query: str) -> Optional[Skill]:
        """
        根据查询匹配技能
        
        Args:
            query: 用户查询
        
        Returns:
            匹配的技能（优先级最高的）
        """
        query_lower = query.lower()
        matched_skills = []
        
        for skill in self._skills.values():
            if not skill.enabled:
                continue
            
            # 检查关键词匹配
            for keyword in skill.trigger_keywords:
                if keyword.lower() in query_lower:
                    matched_skills.append(skill)
                    break
        
        if not matched_skills:
            return None
        
        # 按优先级排序，返回最高优先级的技能
        matched_skills.sort(key=lambda s: s.priority, reverse=True)
        return matched_skills[0]
    
    def get(self, name: str) -> Optional[Skill]:
        """获取技能"""
        return self._skills.get(name)
    
    def list_all(self) -> List[Dict[str, Any]]:
        """列出所有技能"""
        skills = []
        for name, skill in self._skills.items():
            skills.append({
                "name": skill.name,
                "description": skill.description,
                "trigger_keywords": skill.trigger_keywords,
                "category": skill.category,
                "priority": skill.priority,
                "enabled": skill.enabled
            })
        return skills
    
    def list_by_category(self, category: str) -> List[Dict[str, Any]]:
        """按分类列出技能"""
        if category not in self._categories:
            return []
        
        skills = []
        for name in self._categories[category]:
            skill = self._skills[name]
            skills.append({
                "name": skill.name,
                "description": skill.description,
                "trigger_keywords": skill.trigger_keywords,
                "enabled": skill.enabled
            })
        
        return skills
    
    def load_from_directory(self, directory: str) -> int:
        """
        从目录加载技能
        
        Args:
            directory: 技能目录路径
        
        Returns:
            加载的技能数量
        """
        skill_dir = Path(directory)
        if not skill_dir.exists():
            logger.error(f"技能目录不存在: {directory}")
            return 0
        
        loaded_count = 0
        
        # 遍历所有.py文件
        for skill_file in skill_dir.glob("*.py"):
            try:
                # 动态加载模块
                spec = importlib.util.spec_from_file_location(
                    skill_file.stem,
                    skill_file
                )
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                
                # 查找register_skill函数
                if hasattr(module, "register_skill"):
                    module.register_skill(self)
                    loaded_count += 1
                    logger.info(f"从文件加载技能: {skill_file.name}")
            
            except Exception as e:
                logger.error(f"加载技能文件失败 {skill_file.name}: {e}")
        
        return loaded_count


# 全局技能管理器实例
skill_manager = SkillManager()


# 装饰器：快速注册技能
def skill(
    name: str,
    description: str,
    trigger_keywords: List[str],
    category: str = "general",
    priority: int = 0
):
    """
    技能注册装饰器
    
    Args:
        name: 技能名称
        description: 技能描述
        trigger_keywords: 触发关键词
        category: 分类
        priority: 优先级
    """
    def decorator(func: Callable):
        skill_manager.register(
            name=name,
            description=description,
            trigger_keywords=trigger_keywords,
            handler=func,
            category=category,
            priority=priority
        )
        return func
    
    return decorator
