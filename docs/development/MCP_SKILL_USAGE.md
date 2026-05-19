# MCP与Skill扩展模块使用指南

## 一、功能概述

本框架新增了**MCP（Model Context Protocol）**和**Skill（技能）**两大扩展模块，提供强大的扩展能力：

- ✅ **MCP模块**：连接外部MCP服务器，调用MCP工具
- ✅ **Skill模块**：注册和管理技能，根据关键词智能路由
- ✅ **统一API接口**：通过RESTful API管理MCP服务器和技能
- ✅ **动态加载**：支持运行时动态注册和加载

## 二、MCP模块

### 2.1 MCP概述

MCP（Model Context Protocol）是一个开放协议，允许AI模型与外部工具和服务交互。

### 2.2 核心组件

#### MCPServer - MCP服务器配置

```python
from agent_framework.core.mcp.manager import MCPServer

# MCP服务器配置
server = MCPServer(
    name="filesystem",
    command="npx",
    args=["-y", "@modelcontextprotocol/server-filesystem", "/path/to/files"],
    env={"NODE_OPTIONS": "--max-old-space-size=4096"},
    enabled=True
)
```

#### MCPManager - MCP服务器管理器

```python
from agent_framework.core.mcp.manager import mcp_manager

# 注册MCP服务器
mcp_manager.register_server(
    name="filesystem",
    command="npx",
    args=["-y", "@modelcontextprotocol/server-filesystem", "/path/to/files"]
)

# 连接到服务器
await mcp_manager.connect("filesystem")

# 调用工具
result = await mcp_manager.call_tool("read_file", {"path": "/test.txt"})

# 列出所有服务器
servers = mcp_manager.list_servers()

# 列出所有工具
tools = mcp_manager.list_tools()
```

### 2.3 MCP工具适配器

将MCP工具转换为LangChain工具格式：

```python
from agent_framework.core.mcp.tools import create_mcp_tool

# 创建MCP工具
tool = create_mcp_tool(
    name="read_file",
    description="读取文件内容",
    mcp_server="filesystem",
    input_schema={
        "type": "object",
        "properties": {
            "path": {"type": "string", "description": "文件路径"}
        },
        "required": ["path"]
    }
)

# 在Agent中使用
from langchain_core.messages import HumanMessage

result = await tool.ainvoke({"path": "/test.txt"})
print(result)
```

### 2.4 注册MCP工具到工具注册表

```python
from agent_framework.core.mcp.tools import register_mcp_tools_to_registry

# 将所有MCP工具注册到框架工具注册表
register_mcp_tools_to_registry()

# 现在可以在Agent中直接使用
from agent_framework.core.tools.registry import registry

tool = registry.get("read_file")
```

## 三、Skill模块

### 3.1 Skill概述

Skill模块提供技能管理能力，可以根据用户查询自动匹配并执行对应的技能。

### 3.2 核心组件

#### Skill - 技能定义

```python
from agent_framework.core.skills.manager import Skill

# 技能定义
skill = Skill(
    name="weather_query",
    description="查询天气信息",
    trigger_keywords=["天气", "weather", "气温"],
    handler=query_weather,
    category="general",
    priority=10,
    enabled=True
)
```

#### SkillManager - 技能管理器

```python
from agent_framework.core.skills.manager import skill_manager

# 注册技能
skill_manager.register(
    name="weather_query",
    description="查询天气信息",
    trigger_keywords=["天气", "weather", "气温"],
    handler=query_weather,
    category="general",
    priority=10
)

# 匹配技能
skill = skill_manager.match("今天天气怎么样？")

# 列出所有技能
skills = skill_manager.list_all()

# 按分类列出技能
skills = skill_manager.list_by_category("general")
```

### 3.3 使用装饰器注册技能

```python
from agent_framework.core.skills.manager import skill

@skill(
    name="weather_query",
    description="查询天气信息",
    trigger_keywords=["天气", "weather", "气温"],
    category="general",
    priority=10
)
async def query_weather(query: str, **kwargs):
    """查询天气处理函数"""
    # 实现天气查询逻辑
    return {
        "temperature": "25°C",
        "condition": "晴天",
        "humidity": "60%"
    }
```

### 3.4 Skill执行器

```python
from agent_framework.core.skills.executor import SkillExecutor

# 按名称执行技能
result = await SkillExecutor.execute_by_name(
    "weather_query",
    query="今天天气怎么样？"
)

# 根据查询自动匹配并执行
result = await SkillExecutor.execute_by_query(
    "今天天气怎么样？"
)

print(result)
# 输出：
# {
#   "success": True,
#   "result": {
#     "temperature": "25°C",
#     "condition": "晴天",
#     "humidity": "60%"
#   }
# }
```

### 3.5 从文件加载技能

```python
# 创建技能文件：skills/weather.py

from agent_framework.core.skills.manager import skill_manager

def register_skill(manager):
    """注册技能"""
    manager.register(
        name="weather_query",
        description="查询天气信息",
        trigger_keywords=["天气", "weather"],
        handler=query_weather,
        category="general",
        priority=10
    )

async def query_weather(query: str, **kwargs):
    return {"temperature": "25°C"}


# 加载技能
from agent_framework.core.skills.manager import skill_manager

count = skill_manager.load_from_directory("./skills")
print(f"加载了 {count} 个技能")
```

## 四、API接口

### 4.1 MCP服务器接口

#### 列出所有MCP服务器

```bash
GET /api/v1/extensions/mcp/servers
```

**响应：**
```json
{
  "total": 2,
  "servers": [
    {
      "name": "filesystem",
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-filesystem"],
      "enabled": true,
      "connected": true
    }
  ]
}
```

#### 注册MCP服务器

```bash
POST /api/v1/extensions/mcp/servers/register
Content-Type: multipart/form-data

参数：
- name: filesystem
- command: npx
- args: ["-y", "@modelcontextprotocol/server-filesystem", "/path"]
- env: {"NODE_OPTIONS": "--max-old-space-size=4096"}
- enabled: true
```

#### 连接MCP服务器

```bash
POST /api/v1/extensions/mcp/servers/{server_name}/connect
```

#### 断开MCP服务器

```bash
POST /api/v1/extensions/mcp/servers/{server_name}/disconnect
```

#### 列出MCP工具

```bash
GET /api/v1/extensions/mcp/tools
```

#### 调用MCP工具

```bash
POST /api/v1/extensions/mcp/tools/{tool_name}/call
Content-Type: multipart/form-data

参数：
- arguments: {"path": "/test.txt"}
```

### 4.2 Skill技能接口

#### 列出所有技能

```bash
GET /api/v1/extensions/skills
```

**响应：**
```json
{
  "total": 5,
  "skills": [
    {
      "name": "weather_query",
      "description": "查询天气信息",
      "trigger_keywords": ["天气", "weather"],
      "category": "general",
      "priority": 10,
      "enabled": true
    }
  ]
}
```

#### 注册技能

```bash
POST /api/v1/extensions/skills/register
Content-Type: multipart/form-data

参数：
- name: weather_query
- description: 查询天气信息
- trigger_keywords: ["天气", "weather"]
- category: general
- priority: 10
- enabled: true
```

#### 注销技能

```bash
POST /api/v1/extensions/skills/{skill_name}/unregister
```

#### 匹配技能

```bash
POST /api/v1/extensions/skills/match
Content-Type: multipart/form-data

参数：
- query: 今天天气怎么样？
```

**响应：**
```json
{
  "matched": true,
  "skill": {
    "name": "weather_query",
    "description": "查询天气信息",
    "category": "general",
    "priority": 10
  }
}
```

#### 执行技能

```bash
POST /api/v1/extensions/skills/execute
Content-Type: multipart/form-data

参数：
- skill_name: weather_query（与query二选一）
- query: 今天天气怎么样？（与skill_name二选一）
- arguments: {"location": "北京"}
```

**响应：**
```json
{
  "success": true,
  "result": {
    "temperature": "25°C",
    "condition": "晴天"
  }
}
```

## 五、完整使用示例

### 5.1 示例1：文件系统MCP工具

```python
import asyncio
from agent_framework.core.mcp.manager import mcp_manager

async def main():
    # 1. 注册文件系统MCP服务器
    mcp_manager.register_server(
        name="filesystem",
        command="npx",
        args=[
            "-y",
            "@modelcontextprotocol/server-filesystem",
            "/home/user/documents"
        ]
    )
    
    # 2. 连接到服务器
    await mcp_manager.connect("filesystem")
    
    # 3. 列出可用工具
    tools = mcp_manager.list_tools()
    print(f"可用工具: {len(tools)}个")
    
    # 4. 调用工具读取文件
    result = await mcp_manager.call_tool(
        "read_file",
        {"path": "/home/user/documents/test.txt"}
    )
    
    print(f"文件内容: {result}")

asyncio.run(main())
```

### 5.2 示例2：天气查询技能

```python
from agent_framework.core.skills.manager import skill, skill_manager
from agent_framework.core.skills.executor import SkillExecutor

# 注册技能
@skill(
    name="weather_query",
    description="查询天气信息",
    trigger_keywords=["天气", "weather", "气温", "温度"],
    category="general",
    priority=10
)
async def query_weather(query: str, **kwargs):
    """查询天气处理函数"""
    # 这里应该调用实际的天气API
    location = kwargs.get("location", "北京")
    
    # 模拟返回天气数据
    return {
        "location": location,
        "temperature": "25°C",
        "condition": "晴天",
        "humidity": "60%",
        "wind": "东南风3级"
    }

# 使用示例
async def main():
    # 根据用户查询自动匹配并执行
    result = await SkillExecutor.execute_by_query(
        "今天北京天气怎么样？",
        location="北京"
    )
    
    print(result)

import asyncio
asyncio.run(main())
```

### 5.3 示例3：在Agent中集成MCP工具

```python
from agent_framework.core.mcp.manager import mcp_manager
from agent_framework.core.mcp.tools import register_mcp_tools_to_registry
from agent_framework.core.tools.registry import registry
from agent_framework.core.workflows.presets import ToolAgentWorkflow

async def main():
    # 1. 注册并连接MCP服务器
    mcp_manager.register_server(
        name="web_search",
        command="npx",
        args=["-y", "@modelcontextprotocol/server-web-search"]
    )
    
    await mcp_manager.connect("web_search")
    
    # 2. 注册MCP工具到工具注册表
    register_mcp_tools_to_registry()
    
    # 3. 创建Agent工作流
    workflow = ToolAgentWorkflow()
    
    # 4. Agent现在可以使用MCP工具
    result = await workflow.ainvoke({
        "messages": [{"role": "user", "content": "搜索Python最新特性"}]
    })
    
    print(result)

import asyncio
asyncio.run(main())
```

### 5.4 示例4：多技能路由

```python
from agent_framework.core.skills.manager import skill, skill_manager

# 注册多个技能
@skill(name="weather", trigger_keywords=["天气"], priority=10)
async def handle_weather(query: str, **kwargs):
    return {"type": "weather", "data": "25°C"}

@skill(name="news", trigger_keywords=["新闻", "news"], priority=5)
async def handle_news(query: str, **kwargs):
    return {"type": "news", "data": "今日头条..."}

@skill(name="translation", trigger_keywords=["翻译", "translate"], priority=8)
async def handle_translation(query: str, **kwargs):
    return {"type": "translation", "data": "翻译结果..."}

# 使用示例
async def main():
    # 自动匹配技能
    queries = [
        "今天天气怎么样？",      # 匹配weather
        "最近有什么新闻？",      # 匹配news
        "帮我翻译这段文字"       # 匹配translation
    ]
    
    from agent_framework.core.skills.executor import SkillExecutor
    
    for query in queries:
        result = await SkillExecutor.execute_by_query(query)
        print(f"查询: {query}")
        print(f"结果: {result}\n")

import asyncio
asyncio.run(main())
```

## 六、架构设计

### 6.1 MCP模块架构

```
MCP模块
├── manager.py          # MCP服务器管理器
│   ├── MCPServer       # 服务器配置
│   └── MCPManager      # 管理器（单例）
├── tools.py            # 工具适配器
│   └── MCPToolAdapter  # LangChain工具适配
└── __init__.py
```

### 6.2 Skill模块架构

```
Skill模块
├── manager.py          # 技能管理器
│   ├── Skill           # 技能定义
│   └── SkillManager    # 管理器（单例）
├── executor.py         # 技能执行器
│   └── SkillExecutor   # 执行器
└── __init__.py
```

### 6.3 与框架集成

```
框架核心
├── core/
│   ├── mcp/           # MCP模块
│   ├── skills/        # Skill模块
│   ├── tools/         # 工具注册表（集成MCP工具）
│   └── agents/        # Agent（可调用Skill）
└── api/
    └── extensions_routes.py  # 扩展模块API
```

## 七、最佳实践

### 7.1 MCP工具使用建议

1. **按需连接**：只在需要时连接MCP服务器，节省资源
2. **错误处理**：处理MCP工具调用可能的失败情况
3. **权限控制**：限制MCP服务器的访问权限
4. **超时设置**：为MCP调用设置合理的超时时间

### 7.2 Skill技能设计建议

1. **关键词设计**：触发关键词要明确、无歧义
2. **优先级设置**：为技能设置合理的优先级
3. **分类管理**：按业务领域对技能分类
4. **错误处理**：技能处理函数要捕获异常

### 7.3 性能优化

1. **缓存机制**：对频繁调用的MCP工具和Skill结果缓存
2. **异步执行**：所有MCP和Skill调用都是异步的
3. **并发控制**：控制并发调用的数量

## 八、文件清单

| 文件 | 行数 | 说明 |
|------|------|------|
| `agent_framework/core/mcp/manager.py` | 188 | MCP管理器 |
| `agent_framework/core/mcp/tools.py` | 117 | MCP工具适配器 |
| `agent_framework/core/skills/manager.py` | 251 | Skill管理器 |
| `agent_framework/core/skills/executor.py` | 117 | Skill执行器 |
| `agent_framework/api/extensions_routes.py` | 382 | 扩展模块API |

## 九、总结

MCP和Skill模块为框架提供了强大的扩展能力：

✅ **MCP模块**
- 连接外部MCP服务器
- 调用MCP工具
- 与Agent无缝集成

✅ **Skill模块**
- 智能技能路由
- 关键词匹配
- 动态加载

✅ **统一管理**
- RESTful API接口
- 运行时注册
- 易于扩展

通过MCP和Skill模块，框架可以轻松扩展新功能，对接外部服务，实现更复杂的业务场景！
