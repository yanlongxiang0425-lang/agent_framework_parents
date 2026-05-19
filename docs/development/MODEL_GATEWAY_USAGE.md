# Model Gateway使用指南

## 一、功能概述

Model Gateway是智能体框架的模型路由模块，提供以下功能：

- ✅ **按任务类型路由**：自动将不同任务路由到合适的模型
- ✅ **离线/商业模型切换**：支持自建模型与商业API动态切换
- ✅ **统一访问接口**：屏蔽底层模型差异，提供统一API
- ✅ **配置管理**：支持环境变量配置，实时查看配置

## 二、模型分类

### 2.1 任务类型映射

| 任务类型 | 离线模型（自建） | 商业模型 | 用途 |
|---------|----------------|---------|------|
| **ROUTER** | Qwen 7B/14B | qwen-flash | 路由/分类模型 - 业务域分类、物料分类 |
| **MAIN** | Qwen 14B/32B | qwen-plus | 主推理模型 - 指标推导、口径解释 |
| **EMBEDDING** | bge-m3 | text-embedding-v3 | Embedding模型 - 知识入库与查询 |
| **RERANK** | bge-reranker-v2-m3 | qwen3-rerank | Rerank模型 - 召回结果重排 |

### 2.2 部署模式

| 部署模式 | 说明 | API地址 |
|---------|------|---------|
| **offline** | 离线自建模型 | http://localhost:8000/v1 |
| **commercial** | 商业模型API | https://dashscope.aliyuncs.com/compatible-mode/v1 |

## 三、配置说明

### 3.1 环境变量配置 (.env)

```bash
# ============ Model Gateway配置 ============
# 模型部署模式: offline 或 commercial
MODEL_DEPLOY_MODE=offline

# ============ 离线模型配置（自建） ============
# 离线模型API地址（vLLM/TGI等）
OFFLINE_API_BASE=http://localhost:8000/v1
OFFLINE_API_KEY=EMPTY

# 离线模型名称
OFFLINE_ROUTER_MODEL=Qwen/Qwen2.5-7B-Instruct
OFFLINE_MAIN_MODEL=Qwen/Qwen2.5-14B-Instruct
OFFLINE_EMBEDDING_MODEL=BAAI/bge-m3
OFFLINE_RERANK_MODEL=BAAI/bge-reranker-v2-m3

# ============ 商业模型配置（阿里云Qwen） ============
QWEN_API_KEY=your_qwen_api_key
QWEN_API_BASE=https://dashscope.aliyuncs.com/compatible-mode/v1

# 商业模型名称
COMMERCIAL_ROUTER_MODEL=qwen-flash
COMMERCIAL_MAIN_MODEL=qwen-plus
COMMERCIAL_EMBEDDING_MODEL=text-embedding-v3
COMMERCIAL_RERANK_MODEL=qwen3-rerank
```

### 3.2 配置优先级

- 环境变量 > .env文件 > 默认值
- 支持运行时动态切换部署模式

## 四、API接口

### 4.1 查看当前配置

```bash
GET /api/v1/model-gateway/config
```

**响应示例：**
```json
{
  "message": "获取模型配置成功",
  "deploy_mode": "offline",
  "models": {
    "router": {
      "model_name": "Qwen/Qwen2.5-7B-Instruct",
      "api_base": "http://localhost:8000/v1"
    },
    "main": {
      "model_name": "Qwen/Qwen2.5-14B-Instruct",
      "api_base": "http://localhost:8000/v1"
    },
    "embedding": {
      "model_name": "BAAI/bge-m3",
      "api_base": "http://localhost:8000/v1"
    },
    "rerank": {
      "model_name": "BAAI/bge-reranker-v2-m3",
      "api_base": "http://localhost:8000/v1"
    }
  }
}
```

### 4.2 切换部署模式

```bash
POST /api/v1/model-gateway/switch-mode
Content-Type: multipart/form-data

参数：
deploy_mode: commercial
```

**响应示例：**
```json
{
  "message": "部署模式切换成功",
  "deploy_mode": "commercial",
  "config": {
    "deploy_mode": "commercial",
    "models": {
      "router": {
        "model_name": "qwen-flash",
        "api_base": "https://dashscope.aliyuncs.com/compatible-mode/v1"
      },
      "main": {
        "model_name": "qwen-plus",
        "api_base": "https://dashscope.aliyuncs.com/compatible-mode/v1"
      }
    }
  }
}
```

### 4.3 获取任务类型列表

```bash
GET /api/v1/model-gateway/task-types
```

**响应示例：**
```json
{
  "total": 4,
  "task_types": [
    {
      "type": "router",
      "description": "路由/分类模型 - 业务域分类/物料分类辅助",
      "offline_model": "Qwen 7B/14B",
      "commercial_model": "qwen-flash"
    },
    {
      "type": "main",
      "description": "主推理模型 - 指标推导、口径解释",
      "offline_model": "Qwen 14B/32B",
      "commercial_model": "qwen-plus"
    }
  ]
}
```

### 4.4 测试模型

```bash
POST /api/v1/model-gateway/test
Content-Type: multipart/form-data

参数：
task_type: main
test_message: 你好，请介绍一下自己
```

**响应示例：**
```json
{
  "message": "模型测试成功",
  "task_type": "main",
  "deploy_mode": "offline",
  "test_input": "你好，请介绍一下自己",
  "test_output": "你好！我是Qwen，一个大语言模型...",
  "model_name": "Qwen/Qwen2.5-14B-Instruct"
}
```

### 4.5 健康检查

```bash
GET /api/v1/model-gateway/health
```

## 五、Python代码示例

### 5.1 基础使用

```python
from agent_framework.core.model_gateway import (
    get_gateway,
    TaskType,
    get_model_for_task
)

# 获取Model Gateway实例
gateway = get_gateway()

# 方法1: 获取指定任务类型的模型
model = gateway.get_model(TaskType.MAIN)

# 方法2: 使用快捷方法
model = get_model_for_task(TaskType.ROUTER)

# 调用模型
from langchain_core.messages import HumanMessage

response = await model.ainvoke([
    HumanMessage(content="请分析这段文本的情感")
])

print(response.content)
```

### 5.2 智能路由

```python
from agent_framework.core.model_gateway import get_gateway

gateway = get_gateway()

# 根据任务描述自动路由到合适的模型
model = gateway.route_task("帮我分类这个物料的类型")

# 模型会自动选择ROUTER类型
response = await model.ainvoke([
    HumanMessage(content="这个商品属于什么类别：iPhone 15")
])
```

### 5.3 动态切换部署模式

```python
from agent_framework.core.model_gateway import get_gateway, DeployMode

gateway = get_gateway()

# 查看当前配置
config = gateway.get_current_config()
print(f"当前部署模式: {config['deploy_mode']}")

# 切换到商业模型
gateway.switch_deploy_mode(DeployMode.COMMERCIAL.value)

# 现在会使用qwen-plus等商业模型
model = gateway.get_model(TaskType.MAIN)
```

### 5.4 在Agent工作流中使用

```python
from agent_framework.core.model_gateway import get_model_for_task, TaskType
from agent_framework.core.agents.nodes import create_llm_node

# 创建使用ROUTER模型的节点
router_node = create_llm_node(
    llm_provider="custom",
    llm_instance=get_model_for_task(TaskType.ROUTER),
    system_prompt="你是一个专业的分类助手"
)

# 创建使用MAIN模型的节点
main_node = create_llm_node(
    llm_provider="custom",
    llm_instance=get_model_for_task(TaskType.MAIN),
    system_prompt="你是一个智能分析助手"
)
```

### 5.5 自定义模型参数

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

### 6.1 场景1：智能客服分类

```python
from agent_framework.core.model_gateway import get_model_for_task, TaskType
from langchain_core.messages import HumanMessage

# 使用ROUTER模型进行意图分类
router_model = get_model_for_task(TaskType.ROUTER)

user_query = "我想退货，订单号是12345"

# 分类意图
classification = await router_model.ainvoke([
    HumanMessage(content=f"请分类以下用户意图：{user_query}\n选项：退货、咨询、投诉、其他")
])

# 根据分类结果，使用MAIN模型处理
if "退货" in classification.content:
    main_model = get_model_for_task(TaskType.MAIN)
    response = await main_model.ainvoke([
        HumanMessage(content=f"用户想退货，订单号12345，请生成退货流程指引")
    ])
```

### 6.2 场景2：知识库问答

```python
from agent_framework.core.model_gateway import get_gateway, TaskType
from agent_framework.core.rag.knowledge_base import kb_manager

gateway = get_gateway()

# 用户提问
query = "iPhone 15的价格是多少？"

# 1. 使用EMBEDDING模型检索知识（在knowledge_base内部已集成）
kb = kb_manager.get_knowledge_base("product_kb")
search_results = await kb.search(query, top_k=5)

# 2. 使用MAIN模型生成答案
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

### 6.3 场景3：批量处理任务

```python
import asyncio
from agent_framework.core.model_gateway import get_model_for_task, TaskType

async def process_batch():
    """批量处理物料分类"""
    model = get_model_for_task(TaskType.ROUTER)
    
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

| 任务特征 | 推荐任务类型 | 理由 |
|---------|-------------|------|
| 简单分类、路由 | ROUTER | 成本低、速度快 |
| 复杂推理、生成 | MAIN | 能力强、质量高 |
| 文本向量化 | EMBEDDING | 专门优化 |
| 结果重排序 | RERANK | 精度优化 |

### 7.2 部署模式选择

**离线模式优势：**
- 数据安全：数据不出内网
- 成本可控：一次性投入
- 可定制：支持模型微调

**商业模式优势：**
- 开箱即用：无需部署运维
- 持续更新：模型能力不断提升
- 弹性扩展：按需付费

### 7.3 性能优化

1. **模型缓存**：Gateway会自动缓存模型实例，避免重复创建
2. **批量处理**：使用`asyncio.gather()`并发处理多个请求
3. **温度调节**：
   - 分类任务：temperature=0.1（提高确定性）
   - 生成任务：temperature=0.7（保持创造性）

## 八、API接口列表

| 接口 | 方法 | 功能 |
|------|------|------|
| `/api/v1/model-gateway/config` | GET | 获取当前配置 |
| `/api/v1/model-gateway/switch-mode` | POST | 切换部署模式 |
| `/api/v1/model-gateway/task-types` | GET | 获取任务类型列表 |
| `/api/v1/model-gateway/test` | POST | 测试模型 |
| `/api/v1/model-gateway/health` | GET | 健康检查 |

## 九、常见问题

### Q1: 如何判断应该使用哪种任务类型？

**A:** 根据任务特征选择：
- 简单的文本分类、意图识别 → ROUTER
- 复杂的推理、分析、生成 → MAIN
- 向量检索、文本嵌入 → EMBEDDING
- 搜索结果重排 → RERANK

### Q2: 离线模型如何部署？

**A:** 推荐使用vLLM或TGI：
```bash
# 使用vLLM部署Qwen模型
python -m vllm.entrypoints.openai.api_server \
    --model Qwen/Qwen2.5-14B-Instruct \
    --host 0.0.0.0 \
    --port 8000
```

### Q3: 如何自定义模型映射？

**A:** 修改`settings.py`中的配置或设置环境变量：
```bash
export OFFLINE_MAIN_MODEL=your-custom-model
export OFFLINE_API_BASE=http://your-model-server:8000/v1
```

### Q4: 切换模式后需要重启服务吗？

**A:** 不需要。Model Gateway支持运行时动态切换，立即生效。

## 十、总结

Model Gateway为智能体框架提供了灵活的模型管理能力：

- ✅ **解耦业务与模型**：业务代码只关注任务类型，不绑定具体模型
- ✅ **灵活切换**：支持离线/商业模型动态切换
- ✅ **统一接口**：屏蔽底层差异，提供一致的使用体验
- ✅ **易于扩展**：支持自定义任务类型和模型配置

通过Model Gateway，您可以轻松实现模型层的灵活管理，为智能体应用提供强大的模型支持能力！
