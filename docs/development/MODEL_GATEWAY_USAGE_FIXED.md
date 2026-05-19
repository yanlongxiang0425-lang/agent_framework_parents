# Model Gateway使用指南（修正版）

## 一、功能概述

Model Gateway是智能体框架的模型路由模块，根据 `model.txt` 的定义，实现**商业模型按任务类型路由**。

### 核心功能

✅ **按任务类型路由到不同的商业模型**
- ROUTER → qwen-flash（路由/分类）
- MAIN → qwen-plus（主推理）
- EMBEDDING → text-embedding-v3（向量嵌入）
- RERANK → qwen3-rerank（重排序）

✅ **统一访问接口**
- 业务代码只声明task_type，不绑定具体模型
- 自动根据任务类型选择合适的模型

## 二、模型分类（来自model.txt）

### 2.1 任务类型映射表

| 任务类型 | 商业模型 | 作用 |
|---------|---------|------|
| **ROUTER** | qwen-flash | 业务域分类/物料分类辅助 |
| **MAIN** | qwen-plus | 指标推导、口径解释 |
| **EMBEDDING** | text-embedding-v3 | 知识入库与查询 |
| **RERANK** | qwen3-rerank | 召回结果重排 |

### 2.2 Model Gateway架构

```
业务代码
    ↓
声明 task_type (router/main/embedding/rerank)
    ↓
Model Gateway
    ↓
根据 task_type 选择模型
    ↓
创建模型实例
    ↓
调用 Qwen API
```

## 三、配置说明

### 3.1 环境变量配置 (.env)

```bash
# ============ Model Gateway配置（商业模型） ============
# 阿里云Qwen API配置
QWEN_API_KEY=your_qwen_api_key
QWEN_API_BASE=https://dashscope.aliyuncs.com/compatible-mode/v1

# 商业模型名称（按任务类型）
# 1. 路由/分类模型 - 业务域分类/物料分类辅助
ROUTER_MODEL=qwen-flash

# 2. 主推理模型 - 指标推导、口径解释
MAIN_MODEL=qwen-plus

# 3. Embedding模型 - 知识入库与查询
EMBEDDING_MODEL=text-embedding-v3

# 4. Rerank模型 - 召回结果重排
RERANK_MODEL=qwen3-rerank

# LLM通用参数
LLM_TEMPERATURE=0.7
LLM_MAX_TOKENS=4096
```

### 3.2 settings.py配置

已在 `agent_framework/config/settings.py` 中添加：

```python
# ============ Model Gateway配置（商业模型） ============
# 阿里云Qwen API配置
qwen_api_key: Optional[str]
qwen_api_base: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"

# 商业模型名称（按任务类型）
router_model: str = "qwen-flash"           # 路由/分类模型
main_model: str = "qwen-plus"              # 主推理模型
embedding_model: str = "text-embedding-v3" # Embedding模型
rerank_model: str = "qwen3-rerank"         # Rerank模型
```

## 四、API接口

### 4.1 接口列表

| 接口 | 方法 | 功能 |
|------|------|------|
| `/api/v1/model-gateway/config` | GET | 获取当前模型配置 |
| `/api/v1/model-gateway/task-types` | GET | 获取任务类型列表 |
| `/api/v1/model-gateway/test` | POST | 测试模型 |
| `/api/v1/model-gateway/health` | GET | 健康检查 |

### 4.2 使用示例

**1. 查看当前配置**
```bash
curl -X GET "http://localhost:8000/api/v1/model-gateway/config"
```

**响应示例：**
```json
{
  "message": "获取模型配置成功",
  "api_base": "https://dashscope.aliyuncs.com/compatible-mode/v1",
  "models": {
    "router": {
      "model_name": "qwen-flash",
      "description": "路由/分类模型 - 业务域分类/物料分类辅助"
    },
    "main": {
      "model_name": "qwen-plus",
      "description": "主推理模型 - 指标推导、口径解释"
    },
    "embedding": {
      "model_name": "text-embedding-v3",
      "description": "Embedding模型 - 知识入库与查询"
    },
    "rerank": {
      "model_name": "qwen3-rerank",
      "description": "Rerank模型 - 召回结果重排"
    }
  }
}
```

**2. 获取任务类型列表**
```bash
curl -X GET "http://localhost:8000/api/v1/model-gateway/task-types"
```

**响应示例：**
```json
{
  "total": 4,
  "task_types": [
    {
      "type": "router",
      "model": "qwen-flash",
      "description": "路由/分类模型 - 业务域分类/物料分类辅助"
    },
    {
      "type": "main",
      "model": "qwen-plus",
      "description": "主推理模型 - 指标推导、口径解释"
    }
  ]
}
```

**3. 测试模型**
```bash
curl -X POST "http://localhost:8000/api/v1/model-gateway/test" \
  -F "task_type=main" \
  -F "test_message=你好，请介绍一下自己"
```

**响应示例：**
```json
{
  "message": "模型测试成功",
  "task_type": "main",
  "test_input": "你好，请介绍一下自己",
  "test_output": "你好！我是Qwen，一个大语言模型...",
  "model_name": "qwen-plus"
}
```

## 五、Python代码示例

### 5.1 基础使用

```python
from agent_framework.core.model_gateway import (
    get_gateway,
    TaskType,
    get_model_for_task
)
from langchain_core.messages import HumanMessage

# 方法1: 获取指定任务类型的模型
gateway = get_gateway()
model = gateway.get_model(TaskType.MAIN)

# 方法2: 使用快捷方法
model = get_model_for_task(TaskType.ROUTER)

# 调用模型
response = await model.ainvoke([
    HumanMessage(content="请分类这个文本")
])

print(response.content)
```

### 5.2 智能路由

```python
from agent_framework.core.model_gateway import get_gateway

gateway = get_gateway()

# 根据任务描述自动路由到合适的模型
model = gateway.route_task("帮我分类这个物料的类型")
# 自动选择ROUTER类型模型（qwen-flash）

response = await model.ainvoke([
    HumanMessage(content="这个商品属于什么类别：iPhone 15")
])
```

### 5.3 在Agent工作流中使用

```python
from agent_framework.core.model_gateway import get_model_for_task, TaskType
from agent_framework.core.agents.nodes import create_llm_node

# 创建使用ROUTER模型的节点（qwen-flash）
router_node = create_llm_node(
    llm_provider="custom",
    llm_instance=get_model_for_task(TaskType.ROUTER),
    system_prompt="你是一个专业的分类助手"
)

# 创建使用MAIN模型的节点（qwen-plus）
main_node = create_llm_node(
    llm_provider="custom",
    llm_instance=get_model_for_task(TaskType.MAIN),
    system_prompt="你是一个智能分析助手"
)
```

### 5.4 自定义模型参数

```python
from agent_framework.core.model_gateway import get_gateway, TaskType

gateway = get_gateway()

# 获取模型并自定义参数
model = gateway.get_model(
    TaskType.MAIN,
    temperature=0.3,  # 降低温度，提高确定性
    max_tokens=2000   # 限制输出长度
)

response = await model.ainvoke([
    HumanMessage(content="请详细解释这个技术概念")
])
```

## 六、使用场景示例

### 场景1：智能客服意图分类

```python
from agent_framework.core.model_gateway import get_model_for_task, TaskType
from langchain_core.messages import HumanMessage

# 1. 使用ROUTER模型（qwen-flash）进行意图分类
router_model = get_model_for_task(TaskType.ROUTER)

user_query = "我想退货，订单号是12345"

# 分类意图
classification = await router_model.ainvoke([
    HumanMessage(content=f"请分类以下用户意图：{user_query}\n选项：退货、咨询、投诉、其他")
])

# 2. 根据意图使用MAIN模型（qwen-plus）处理
if "退货" in classification.content:
    main_model = get_model_for_task(TaskType.MAIN)
    response = await main_model.ainvoke([
        HumanMessage(content=f"用户想退货，订单号12345，请生成退货流程指引")
    ])
```

### 场景2：知识库问答

```python
from agent_framework.core.model_gateway import get_gateway, TaskType
from agent_framework.core.rag.knowledge_base import kb_manager

gateway = get_gateway()

# 用户提问
query = "iPhone 15的价格是多少？"

# 1. 使用EMBEDDING模型检索知识（text-embedding-v3）
kb = kb_manager.get_knowledge_base("product_kb")
search_results = await kb.search(query, top_k=5)

# 2. 使用MAIN模型生成答案（qwen-plus）
main_model = gateway.get_model(TaskType.MAIN)

context = "\n".join([r['content'] for r in search_results])

answer = await main_model.ainvoke([
    HumanMessage(content=f"""
    根据以下知识回答问题：
    
    知识：
    {context}
    
    问题：{query}
    """)
])
```

### 场景3：批量处理任务

```python
import asyncio
from agent_framework.core.model_gateway import get_model_for_task, TaskType

async def process_batch():
    """批量处理物料分类"""
    model = get_model_for_task(TaskType.ROUTER)  # qwen-flash
    
    tasks = [
        "分类：iPhone 15 Pro Max",
        "分类：MacBook Air M3",
        "分类：AirPods Pro 2"
    ]
    
    # 并发处理
    responses = await asyncio.gather(*[
        model.ainvoke([HumanMessage(content=task)])
        for task in tasks
    ])
    
    for task, response in zip(tasks, responses):
        print(f"{task} -> {response.content}")

asyncio.run(process_batch())
```

## 七、最佳实践

### 7.1 模型选择建议

| 任务特征 | 推荐任务类型 | 模型 | 理由 |
|---------|-------------|------|------|
| 简单分类、路由 | ROUTER | qwen-flash | 成本低、速度快 |
| 复杂推理、生成 | MAIN | qwen-plus | 能力强、质量高 |
| 文本向量化 | EMBEDDING | text-embedding-v3 | 专门优化 |
| 结果重排序 | RERANK | qwen3-rerank | 精度优化 |

### 7.2 性能优化

1. **模型缓存**：Gateway会自动缓存模型实例，避免重复创建
2. **批量处理**：使用`asyncio.gather()`并发处理多个请求
3. **温度调节**：
   - 分类任务：temperature=0.1（提高确定性）
   - 生成任务：temperature=0.7（保持创造性）

## 八、已实现的文件

| 文件 | 行数 | 说明 |
|------|------|------|
| `agent_framework/config/settings.py` | 更新 | 新增4种商业模型配置 |
| `agent_framework/core/model_gateway/gateway.py` | 53 | 核心Gateway实现 |
| `agent_framework/core/model_gateway/__init__.py` | 18 | 模块初始化 |
| `agent_framework/api/model_gateway_routes.py` | 144 | API接口 |

## 九、总结

Model Gateway实现了**商业模型按任务类型路由**的核心需求：

✅ **4种任务类型路由**
- ROUTER → qwen-flash
- MAIN → qwen-plus
- EMBEDDING → text-embedding-v3
- RERANK → qwen3-rerank

✅ **统一访问接口**
- 业务代码只声明task_type
- 自动选择对应的商业模型

✅ **易于使用**
- Python API简单直观
- RESTful API完整
- 支持智能路由

通过Model Gateway，您可以轻松实现按任务类型使用不同的商业模型，满足业务需求！
