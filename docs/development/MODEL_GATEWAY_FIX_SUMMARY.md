# Model Gateway修正总结

## 一、需求理解修正

### ❌ 错误理解
之前错误理解为：**离线自建模型 vs 商业模型** 的切换

### ✅ 正确理解
实际需求是：**商业模型内部的4种类型路由**

根据 `model.txt` 文件：

| 类型 | 商业模型 | 作用 |
|------|---------|------|
| 路由/分类模型 | qwen-flash | 业务域分类/物料分类辅助 |
| 主推理模型 | qwen-plus | 指标推导、口径解释 |
| Embedding模型 | text-embedding-v3 | 知识入库与查询 |
| Rerank模型 | qwen3-rerank | 召回结果重排 |

## 二、修正内容

### 2.1 删除了不必要的概念

❌ **删除了**：
- `DeployMode` 枚举（offline/commercial）
- `switch_deploy_mode()` 方法
- 离线模型相关配置

### 2.2 简化了配置

**settings.py 修改前**（错误）：
```python
model_deploy_mode: str = "offline"
offline_router_model: str = "Qwen/Qwen2.5-7B-Instruct"
offline_main_model: str = "Qwen/Qwen2.5-14B-Instruct"
commercial_router_model: str = "qwen-flash"
commercial_main_model: str = "qwen-plus"
```

**settings.py 修改后**（正确）：
```python
# 商业模型名称（按任务类型）
router_model: str = "qwen-flash"           # 路由/分类模型
main_model: str = "qwen-plus"              # 主推理模型
embedding_model: str = "text-embedding-v3" # Embedding模型
rerank_model: str = "qwen3-rerank"         # Rerank模型
```

### 2.3 简化了Gateway类

**gateway.py 修改前**（错误）：
```python
class ModelGateway:
    def __init__(self, deploy_mode: str = None):
        self.deploy_mode = DeployMode(deploy_mode)
    
    def switch_deploy_mode(self, deploy_mode: str):
        """切换部署模式"""
        self.deploy_mode = DeployMode(deploy_mode)
```

**gateway.py 修改后**（正确）：
```python
class ModelGateway:
    """按任务类型路由到不同的商业模型"""
    
    TASK_MODEL_MAPPING = {
        TaskType.ROUTER: "router_model",        # qwen-flash
        TaskType.MAIN: "main_model",            # qwen-plus
        TaskType.EMBEDDING: "embedding_model",  # text-embedding-v3
        TaskType.RERANK: "rerank_model",        # qwen3-rerank
    }
    
    def get_model(self, task_type: TaskType) -> BaseChatModel:
        """获取指定任务类型的模型"""
        model_name = getattr(settings, self.TASK_MODEL_MAPPING[task_type])
        # 创建模型实例...
```

### 2.4 简化了API接口

**删除了**：
- `POST /api/v1/model-gateway/switch-mode` （切换部署模式）

**保留并简化了**：
- `GET /api/v1/model-gateway/config` - 查看配置
- `GET /api/v1/model-gateway/task-types` - 任务类型列表
- `POST /api/v1/model-gateway/test` - 测试模型
- `GET /api/v1/model-gateway/health` - 健康检查

## 三、修正后的文件

| 文件 | 状态 | 说明 |
|------|------|------|
| `agent_framework/config/settings.py` | ✅ 已修正 | 简化为4种商业模型配置 |
| `agent_framework/core/model_gateway/gateway.py` | ✅ 已重写 | 简化为任务类型路由 |
| `agent_framework/core/model_gateway/__init__.py` | ✅ 已修正 | 移除DeployMode导出 |
| `agent_framework/api/model_gateway_routes.py` | ✅ 已重写 | 移除切换模式接口 |
| `docs/MODEL_GATEWAY_USAGE_FIXED.md` | ✅ 新增 | 修正后的使用文档 |

## 四、核心逻辑

### 4.1 任务类型路由流程

```
业务代码声明 task_type
    ↓
    ROUTER → qwen-flash
    MAIN → qwen-plus
    EMBEDDING → text-embedding-v3
    RERANK → qwen3-rerank
    ↓
Model Gateway 获取对应模型
    ↓
创建模型实例（缓存）
    ↓
调用 Qwen API
```

### 4.2 代码示例

```python
from agent_framework.core.model_gateway import get_model_for_task, TaskType

# 获取路由模型（qwen-flash）
router_model = get_model_for_task(TaskType.ROUTER)

# 获取主推理模型（qwen-plus）
main_model = get_model_for_task(TaskType.MAIN)

# 调用模型
response = await main_model.ainvoke([
    HumanMessage(content="请解释这个概念")
])
```

## 五、API接口示例

### 5.1 查看配置

```bash
GET /api/v1/model-gateway/config
```

**响应：**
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
    }
  }
}
```

### 5.2 测试模型

```bash
POST /api/v1/model-gateway/test
参数：
- task_type: main
- test_message: 你好
```

**响应：**
```json
{
  "message": "模型测试成功",
  "task_type": "main",
  "test_input": "你好",
  "test_output": "你好！我是Qwen...",
  "model_name": "qwen-plus"
}
```

## 六、环境变量配置

```bash
# .env 文件

# 阿里云Qwen API
QWEN_API_KEY=your_qwen_api_key
QWEN_API_BASE=https://dashscope.aliyuncs.com/compatible-mode/v1

# 商业模型（按任务类型）
ROUTER_MODEL=qwen-flash
MAIN_MODEL=qwen-plus
EMBEDDING_MODEL=text-embedding-v3
RERANK_MODEL=qwen3-rerank
```

## 七、使用建议

### 7.1 任务类型选择

| 场景 | 使用任务类型 | 模型 |
|------|-------------|------|
| 文本分类、意图识别 | ROUTER | qwen-flash |
| 复杂推理、内容生成 | MAIN | qwen-plus |
| 向量检索、文本嵌入 | EMBEDDING | text-embedding-v3 |
| 搜索结果重排 | RERANK | qwen3-rerank |

### 7.2 最佳实践

1. **分类任务**：使用ROUTER（qwen-flash），成本低、速度快
2. **推理任务**：使用MAIN（qwen-plus），能力强、质量高
3. **向量检索**：使用EMBEDDING（text-embedding-v3），专门优化
4. **结果重排**：使用RERANK（qwen3-rerank），精度优化

## 八、总结

✅ **已完成修正**
- 移除了离线/商业切换的概念
- 简化为4种商业模型的任务类型路由
- 删除了不必要的API接口
- 更新了配置和文档

✅ **核心功能**
- 按任务类型路由到对应商业模型
- 统一的模型访问接口
- 模型实例缓存

✅ **符合需求**
- 完全按照 model.txt 的定义实现
- 支持4种商业模型的自动路由
- 业务代码只声明task_type，不绑定具体模型

所有代码已修正完成，符合实际需求！
