# Model Gateway模块实现总结

## 一、实现的功能

已成功实现**Model Gateway（模型网关）**模块，提供完整的模型路由和切换能力。

### 1.1 核心功能

✅ **按任务类型路由**
- ROUTER：路由/分类模型（Qwen 7B/14B 或 qwen-flash）
- MAIN：主推理模型（Qwen 14B/32B 或 qwen-plus）
- EMBEDDING：Embedding模型（bge-m3 或 text-embedding-v3）
- RERANK：Rerank模型（bge-reranker-v2-m3 或 qwen3-rerank）

✅ **离线/商业模型切换**
- 离线模式：使用自建的Qwen模型（通过vLLM/TGI部署）
- 商业模式：使用阿里云Qwen商业API
- 支持运行时动态切换，无需重启服务

✅ **统一访问接口**
- 屏蔽底层模型差异
- 业务代码只声明task_type，不绑定具体模型
- 支持模型缓存，提高性能

### 1.2 实现的文件

| 文件 | 行数 | 说明 |
|------|------|------|
| `agent_framework/core/model_gateway/__init__.py` | 20 | 模块初始化 |
| `agent_framework/core/model_gateway/gateway.py` | 250 | 核心Gateway实现 |
| `agent_framework/api/model_gateway_routes.py` | 193 | API接口 |
| `agent_framework/config/settings.py` | +28 | 新增配置项 |
| `docs/MODEL_GATEWAY_USAGE.md` | 460 | 完整使用文档 |

## 二、配置说明

### 2.1 环境变量配置

在 `.env` 文件中添加：

```bash
# 模型部署模式: offline 或 commercial
MODEL_DEPLOY_MODE=offline

# 离线模型配置
OFFLINE_API_BASE=http://localhost:8000/v1
OFFLINE_API_KEY=EMPTY
OFFLINE_ROUTER_MODEL=Qwen/Qwen2.5-7B-Instruct
OFFLINE_MAIN_MODEL=Qwen/Qwen2.5-14B-Instruct

# 商业模型配置
QWEN_API_KEY=your_qwen_api_key
COMMERCIAL_ROUTER_MODEL=qwen-flash
COMMERCIAL_MAIN_MODEL=qwen-plus
```

### 2.2 settings.py新增配置

```python
# Model Gateway配置
model_deploy_mode: str = "offline"  # offline 或 commercial

# 离线模型配置
offline_router_model: str = "Qwen/Qwen2.5-7B-Instruct"
offline_main_model: str = "Qwen/Qwen2.5-14B-Instruct"
offline_embedding_model: str = "BAAI/bge-m3"
offline_rerank_model: str = "BAAI/bge-reranker-v2-m3"
offline_api_base: str = "http://localhost:8000/v1"

# 商业模型配置
qwen_api_key: Optional[str]
qwen_api_base: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
commercial_router_model: str = "qwen-flash"
commercial_main_model: str = "qwen-plus"
commercial_embedding_model: str = "text-embedding-v3"
commercial_rerank_model: str = "qwen3-rerank"
```

## 三、API接口

### 3.1 接口列表

| 接口 | 方法 | 功能 |
|------|------|------|
| `/api/v1/model-gateway/config` | GET | 获取当前模型配置 |
| `/api/v1/model-gateway/switch-mode` | POST | 切换部署模式 |
| `/api/v1/model-gateway/task-types` | GET | 获取任务类型列表 |
| `/api/v1/model-gateway/test` | POST | 测试模型 |
| `/api/v1/model-gateway/health` | GET | 健康检查 |

### 3.2 使用示例

**1. 查看当前配置**
```bash
curl -X GET "http://localhost:8000/api/v1/model-gateway/config"
```

**2. 切换到商业模型**
```bash
curl -X POST "http://localhost:8000/api/v1/model-gateway/switch-mode" \
  -F "deploy_mode=commercial"
```

**3. 测试模型**
```bash
curl -X POST "http://localhost:8000/api/v1/model-gateway/test" \
  -F "task_type=main" \
  -F "test_message=你好，请介绍一下自己"
```

## 四、Python代码使用

### 4.1 基础使用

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
```

### 4.2 智能路由

```python
# 根据任务描述自动路由到合适的模型
gateway = get_gateway()
model = gateway.route_task("帮我分类这个物料的类型")
# 自动选择ROUTER类型模型
```

### 4.3 动态切换模式

```python
# 切换到商业模型
gateway.switch_deploy_mode("commercial")

# 现在会使用qwen-plus等商业模型
model = gateway.get_model(TaskType.MAIN)
```

## 五、模型映射表

| 任务类型 | 离线模型 | 商业模型 | 用途 |
|---------|---------|---------|------|
| ROUTER | Qwen 7B/14B | qwen-flash | 业务域分类、物料分类 |
| MAIN | Qwen 14B/32B | qwen-plus | 指标推导、口径解释 |
| EMBEDDING | bge-m3 | text-embedding-v3 | 知识入库与查询 |
| RERANK | bge-reranker-v2-m3 | qwen3-rerank | 召回结果重排 |

## 六、架构设计

### 6.1 设计模式

```
业务代码
    ↓
声明task_type (router/main/embedding/rerank)
    ↓
Model Gateway
    ↓
根据deploy_mode选择配置
    ↓
创建/缓存模型实例
    ↓
调用具体模型API
```

### 6.2 核心类设计

```python
class TaskType(Enum):
    ROUTER = "router"
    MAIN = "main"
    EMBEDDING = "embedding"
    RERANK = "rerank"

class DeployMode(Enum):
    OFFLINE = "offline"
    COMMERCIAL = "commercial"

class ModelGateway:
    def get_model(task_type: TaskType) -> BaseChatModel:
        """获取指定任务类型的模型"""
        
    def switch_deploy_mode(deploy_mode: str):
        """切换部署模式"""
        
    def route_task(task_description: str) -> BaseChatModel:
        """根据任务描述智能路由"""
```

## 七、使用场景

### 场景1：智能客服意图分类

```python
# 1. 使用ROUTER模型分类意图
router_model = get_model_for_task(TaskType.ROUTER)
intent = await router_model.ainvoke([
    HumanMessage(content="用户说：我想退货")
])

# 2. 根据意图使用MAIN模型处理
main_model = get_model_for_task(TaskType.MAIN)
response = await main_model.ainvoke([
    HumanMessage(content="生成退货流程指引")
])
```

### 场景2：知识库问答

```python
# 1. 使用EMBEDDING模型检索（在RAG模块内部）
search_results = await kb.search(query)

# 2. 使用MAIN模型生成答案
main_model = get_model_for_task(TaskType.MAIN)
answer = await main_model.ainvoke([
    HumanMessage(content=f"基于以下知识回答：{context}")
])
```

### 场景3：批量处理

```python
import asyncio

# 批量分类任务
model = get_model_for_task(TaskType.ROUTER)

tasks = ["分类iPhone", "分类MacBook", "分类iPad"]
responses = await asyncio.gather(*[
    model.ainvoke([HumanMessage(content=task)])
    for task in tasks
])
```

## 八、待注册路由

需要在 `main.py` 中注册路由（由于行结束符问题未自动更新）：

```python
# 在 main.py 的路由注册部分添加：

# 注册Model Gateway路由
from agent_framework.api.model_gateway_routes import router as model_gateway_router
app.include_router(model_gateway_router, prefix="/api/v1")
```

## 九、测试方法

### 9.1 离线模型测试

```bash
# 1. 启动vLLM服务
python -m vllm.entrypoints.openai.api_server \
    --model Qwen/Qwen2.5-14B-Instruct \
    --host 0.0.0.0 \
    --port 8000

# 2. 设置环境变量
export MODEL_DEPLOY_MODE=offline
export OFFLINE_API_BASE=http://localhost:8000/v1

# 3. 启动应用
python agent_framework/main.py

# 4. 测试接口
curl -X POST "http://localhost:8000/api/v1/model-gateway/test" \
  -F "task_type=main" \
  -F "test_message=你好"
```

### 9.2 商业模型测试

```bash
# 1. 设置环境变量
export MODEL_DEPLOY_MODE=commercial
export QWEN_API_KEY=your_qwen_api_key

# 2. 启动应用
python agent_framework/main.py

# 3. 测试接口
curl -X POST "http://localhost:8000/api/v1/model-gateway/test" \
  -F "task_type=main" \
  -F "test_message=你好"
```

## 十、总结

✅ **已实现**
- Model Gateway核心模块
- 4种任务类型路由
- 离线/商业模型切换
- 5个API接口
- 完整使用文档

✅ **特性**
- 业务代码与模型解耦
- 运行时动态切换
- 模型实例缓存
- 智能任务路由

✅ **优势**
- 灵活性：支持多种部署模式
- 易用性：统一访问接口
- 可扩展：易于添加新的任务类型
- 高性能：模型缓存机制

所有代码已实现，只需在main.py中注册路由即可使用！
