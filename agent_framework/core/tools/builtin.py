"""
内置工具模块
提供常用的内置工具
"""
from typing import Dict, Optional
from pydantic import BaseModel, Field
from langchain_core.tools import tool

from agent_framework.core.tools.registry import registry


# ============ 搜索工具 ============

@tool
def web_search(query: str, num_results: int = 5) -> str:
    """在网络上搜索信息"""
    return f"搜索 '{query}' 的前 {num_results} 条结果"


# ============ 计算工具 ============

@tool
def calculator(expression: str) -> str:
    """计算数学表达式"""
    try:
        import math
        allowed_names = {
            "abs": abs, "round": round, "min": min, "max": max,
            "sqrt": math.sqrt, "sin": math.sin, "cos": math.cos,
            "tan": math.tan, "log": math.log, "exp": math.exp,
            "pi": math.pi, "e": math.e
        }
        result = eval(expression, {"__builtins__": {}}, allowed_names)
        return str(result)
    except Exception as e:
        return f"计算错误: {str(e)}"


# ============ 时间工具 ============

@tool
def get_current_time(timezone: str = "Asia/Shanghai") -> str:
    """获取当前时间"""
    from datetime import datetime
    try:
        import pytz
        tz = pytz.timezone(timezone)
        current_time = datetime.now(tz)
        return current_time.strftime("%Y-%m-%d %H:%M:%S %Z")
    except Exception as e:
        return f"获取时间错误: {str(e)}"


# ============ JSON工具 ============

@tool
def json_parser(json_string: str) -> str:
    """解析JSON字符串"""
    import json
    try:
        result = json.loads(json_string)
        return json.dumps(result, indent=2, ensure_ascii=False)
    except json.JSONDecodeError as e:
        return f"JSON解析错误: {str(e)}"


# ============ 文本处理工具 ============

@tool
def text_processor(text: str, operation: str = "summarize") -> str:
    """文本处理工具"""
    operations = {
        "summarize": "摘要",
        "translate": "翻译",
        "extract": "提取关键信息"
    }
    
    if operation not in operations:
        return f"不支持的操作类型: {operation}"
    
    return f"对文本执行'{operations[operation]}'操作的结果"


# ============ 数据库查询工具 ============

@tool
def database_query(query: str, database: str = "default") -> str:
    """执行数据库查询"""
    return f"在数据库 '{database}' 执行查询: {query}"


# ============ HTTP请求工具 ============

@tool
async def http_request(url: str, method: str = "GET", headers: Dict = None, body: str = None) -> str:
    """发送HTTP请求"""
    import httpx
    
    try:
        async with httpx.AsyncClient() as client:
            response = await client.request(
                method=method,
                url=url,
                headers=headers,
                content=body
            )
            return f"状态码: {response.status_code}\n响应: {response.text[:500]}"
    except Exception as e:
        return f"请求错误: {str(e)}"


# ============ 注册所有内置工具 ============

def register_builtin_tools():
    """注册所有内置工具"""
    registry.register(web_search, category="search")
    registry.register(calculator, category="utility")
    registry.register(get_current_time, category="utility")
    registry.register(json_parser, category="utility")
    registry.register(text_processor, category="nlp")
    registry.register(database_query, category="database")
    registry.register(http_request, category="network")


# 自动注册
register_builtin_tools()

