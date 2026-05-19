# LangChain & LangGraph 智能体框架架构文档

## 一、项目概述

本项目是一个基于 LangChain 1.3.x 和 LangGraph 1.2.x 构建的智能体开发框架，采用分层架构设计，提供完整的AI Agent开发能力，包括工作流编排、工具管理、向量检索、会话管理等功能。

### 技术栈版本

| 组件 | 版本 | 说明 |
|------|------|------|
| LangChain | 1.3.1 | LLM抽象层 |
| LangGraph | 1.2.0 | Agent工作流编排 |
| FastAPI | 0.115.6 | Web框架 |
| PostgreSQL + PGVector | - | 结构化存储与向量检索 |
| Redis | 5.2.1 | 缓存与会话管理 |
| LangSmith | 0.8.5 | 监控与调试 |

---

## 二、项目目录结构

```
agent_framework/
├── api/                    # API层 - 对外接口
│   ├── routes.py          # 路由端点定义
│   ├── rag_routes.py      # RAG知识库路由
│   └── schemas.py         # 请求/响应数据模型
├── config/                 # 配置层 - 环境管理
│   ├── settings.py        # 应用配置（Pydantic Settings）
│   └── logging_config.py  # 日志配置
├── core/                   # 核心层 - 业务逻辑
│   ├── agents/            # Agent模块
│   │   ├── state.py       # 状态定义
│   │   └── nodes.py       # 节点函数
│   ├── llm/               # LLM适配层
│   │   ├── base.py        # 基础接口
│   │   └── llm_factory.py # 工厂模式
│   ├── tools/             # 工具模块
│   │   ├── base.py        # 工具基类
│   │   ├── registry.py    # 工具注册表
│   │   └── builtin.py     # 内置工具
│   ├── workflows/         # 工作流模块
│   │   ├── base.py        # 工作流基类
│   │   └── presets.py     # 预定义工作流
│   └── rag/               # RAG知识库模块
│       ├── document_loaders.py    # 文档加载器
│       ├── text_splitters.py     # 文本分片器
│       └── knowledge_base.py     # 知识库管理
├── db/                     # 数据层 - 持久化
│   ├── database.py        # PostgreSQL连接
│   ├── cache.py           # Redis缓存
│   └── vector_store.py    # 向量存储
├── utils/                  # 工具函数
│   └── security.py        # 安全脱敏
├── tests/                  # 测试
│   └── test_main.py       # 测试用例
├── docs/                   # 文档
│   └── RAG_USAGE.md       # RAG使用指南
└── main.py                 # 应用入口
```

---

## 三、分层架构详解

### 3.1 配置层 (config/)

**职责**：管理应用配置、环境变量、日志系统

#### 3.1.1 settings.py - 应用配置模块

**作用**：基于Pydantic Settings实现环境配置管理，支持从.env文件加载配置

**关键类与处理逻辑**：

```python
class Settings(BaseSettings):
    """应用配置类"""
    
    # 配置加载机制
    model_config = SettingsConfigDict(
        env_file=".env",              # 从.env文件加载
        env_file_encoding="utf-8",    # 文件编码
        case_sensitive=False,         # 不区分大小写
        extra="ignore"                # 忽略多余字段
    )
```

**配置项分组**：

1. **应用配置**
   - `app_name`: 应用名称
   - `app_version`: 应用版本
   - `debug`: 调试模式开关

2. **LLM配置**
   - `openai_api_key`: OpenAI API密钥
   - `openai_api_base`: API基础URL（支持自定义端点）
   - `openai_model`: 默认模型（gpt-4o）
   - `anthropic_api_key`: Anthropic API密钥
   - `llm_temperature`: 温度参数（默认0.7）
   - `llm_max_tokens`: 最大token数（默认4096）

3. **数据库配置**
   - `postgres_host/port/user/password/db`: PostgreSQL连接参数
   - 动态属性：`postgres_url`、`async_postgres_url`（生成连接URL）

4. **Redis配置**
   - `redis_host/port/password/db`: Redis连接参数
   - 动态属性：`redis_url`（生成连接URL）

5. **Embedding配置**
   - `embedding_model`: Embedding模型（BAAI/bge-m3）
   - `rerank_model`: Rerank模型（BAAI/bge-reranker-v2-m3）
   - `embedding_device`: 计算设备（cpu/cuda）

6. **Agent配置**
   - `agent_max_iterations`: 最大迭代次数
   - `agent_timeout`: 超时时间
   - `checkpoint_enabled`: 是否启用检查点

**处理流程**：
```
启动 → 读取.env文件 → 解析环境变量 → 验证配置 → 创建全局实例
```

#### 3.1.2 logging_config.py - 日志配置模块

**作用**：统一配置应用日志系统

**关键函数**：
- `setup_logging()`: 配置日志格式、处理器、日志级别
- `get_logger()`: 获取指定名称的日志器

**日志格式**：
```
%(asctime)s - %(name)s - %(levelname)s - %(message)s
```

---

### 3.2 API层 (api/)

**职责**：定义HTTP接口、请求/响应模型、路由处理

#### 3.2.1 schemas.py - 数据模型定义

**作用**：使用Pydantic定义所有API的请求和响应数据模型

**请求模型**：

| 模型 | 用途 | 关键字段 |
|------|------|----------|
| `ChatRequest` | 对话请求 | message, session_id, user_id, context |
| `AgentExecuteRequest` | Agent执行请求 | task, agent_type, session_id, config |
| `VectorSearchRequest` | 向量搜索请求 | query, top_k, filter_metadata |

**响应模型**：

| 模型 | 用途 | 关键字段 |
|------|------|----------|
| `ChatResponse` | 对话响应 | response, session_id, created_at |
| `AgentExecuteResponse` | Agent执行响应 | result, session_id, status, steps |
| `VectorSearchResponse` | 向量搜索响应 | documents, query, total |
| `HealthResponse` | 健康检查响应 | status, version, services |

#### 3.2.2 routes.py - 路由端点定义

**作用**：定义FastAPI路由端点，处理HTTP请求

**接口列表**：

1. **健康检查**
   - `GET /api/v1/health`: 检查服务状态
   - 检测数据库、Redis连接状态
   - 返回服务健康状态

2. **对话接口**
   - `POST /api/v1/chat`: 对话交互
   - 流程：创建会话 → 构建工作流 → 执行 → 保存消息 → 返回结果

3. **Agent执行**
   - `POST /api/v1/agent/execute`: 执行Agent任务
   - 支持3种Agent类型：conversational、tool、react

4. **向量搜索**
   - `POST /api/v1/vector/search`: 向量相似度搜索
   - 流程：初始化Embedding → 向量化查询 → 搜索 → 重排 → 返回结果

5. **工具管理**
   - `GET /api/v1/tools`: 获取工具列表
   - `GET /api/v1/tools/categories`: 获取工具分类

6. **会话管理**
   - `GET /api/v1/sessions/{session_id}`: 获取会话信息
   - `DELETE /api/v1/sessions/{session_id}`: 删除会话

7. **流式响应**
   - `POST /api/v1/chat/stream`: 流式对话
   - 支持SSE（Server-Sent Events）

---

### 3.3 核心层 (core/)

**职责**：实现核心业务逻辑，包括Agent、LLM、工具、工作流

#### 3.3.1 agents/ - Agent模块

##### state.py - 状态定义

**作用**：使用TypedDict定义Agent运行时的状态结构

**状态类型**：

```python
class AgentState(TypedDict):
    """基础Agent状态"""
    messages: Annotated[List[BaseMessage], add_messages]  # 消息历史（自动合并）
    current_step: str                  # 当前执行步骤
    tool_calls: List[Dict[str, Any]]   # 工具调用记录
    context: Dict[str, Any]            # 上下文信息
    metadata: Dict[str, Any]           # 元数据
```

**派生状态类**：

| 状态类 | 用途 | 特有字段 |
|--------|------|----------|
| `ConversationalAgentState` | 对话型Agent | session_id, user_id, intent, entities |
| `RAGAgentState` | RAG检索增强 | query, documents, ranked_documents, answer, sources |
| `MultiStepAgentState` | 多步骤Agent | task, steps, current_step_index, step_results |
| `ToolAgentState` | 工具调用Agent | available_tools, selected_tools, tool_outputs, iteration_count |

**关键技术**：使用`Annotated[List[BaseMessage], add_messages]`实现消息自动合并

##### nodes.py - 节点函数

**作用**：定义LangGraph工作流中的节点函数

**节点类型**：

1. **LLM节点** - `create_llm_node()`
   ```python
   # 处理流程：
   接收状态 → 添加系统提示 → 调用LLM → 返回新状态
   ```

2. **工具节点** - `create_tool_node()`
   ```python
   # 处理流程：
   获取最后消息 → 解析工具调用 → 执行工具 → 记录结果 → 返回状态
   ```

3. **路由节点** - `create_router_node()`
   ```python
   # 处理流程：
   遍历路由规则 → 条件判断 → 返回目标节点名称
   ```

4. **继续判断** - `should_continue()`
   ```python
   # 判断逻辑：
   检查迭代次数 → 检查是否有工具调用 → 返回"tools"或"end"
   ```

---

#### 3.3.2 llm/ - LLM适配层

##### base.py - 基础接口

**作用**：定义LLM适配器的统一接口

```python
class BaseLLMAdapter(ABC):
    """LLM适配器基类"""
    
    # 核心方法
    @abstractmethod
    def get_model(self) -> BaseChatModel:
        """获取LangChain聊天模型实例"""
        pass
    
    @abstractmethod
    async def ainvoke(self, messages, **kwargs) -> BaseMessage:
        """异步调用模型"""
        pass
    
    # 辅助方法
    def invoke(self, messages, **kwargs) -> BaseMessage:
        """同步调用"""
        
    def bind_tools(self, tools, **kwargs):
        """绑定工具"""
        
    def with_structured_output(self, schema, **kwargs):
        """结构化输出"""
```

##### llm_factory.py - 工厂类

**作用**：使用工厂模式创建不同LLM提供商的适配器

**适配器实现**：

1. **OpenAIAdapter**
   ```python
   # LangChain 1.3.x API更新
   ChatOpenAI(
       model=model_name,
       temperature=temperature,
       max_tokens=max_tokens,
       api_key=settings.openai_api_key,    # 新参数名
       base_url=settings.openai_api_base,  # 新参数名
   )
   ```

2. **AnthropicAdapter**
   ```python
   ChatAnthropic(
       model=model_name,
       api_key=settings.anthropic_api_key,  # 新参数名
   )
   ```

**工厂类方法**：

```python
class LLMFactory:
    # 注册适配器
    @classmethod
    def register_adapter(cls, name, adapter_class):
        
    # 创建适配器
    @classmethod
    def create(cls, provider="openai", **kwargs):
        # 1. 验证提供商
        # 2. 应用默认配置
        # 3. 创建适配器实例
        
    # 获取默认适配器
    @classmethod
    def get_default(cls):
```

---

#### 3.3.3 tools/ - 工具模块

##### base.py - 工具基类

**作用**：定义工具基类和装饰器

**关键类**：

```python
class BaseAgentTool(BaseTool):
    """Agent工具基类"""
    name: str              # 工具名称
    description: str       # 工具描述
    args_schema: Type[BaseModel]  # 参数模型
    version: str           # 版本
    tags: List[str]        # 标签
```

**装饰器**：

```python
@tool(name="tool_name", description="工具描述")
def my_tool(param: str) -> str:
    """工具实现"""
    return result

@async_tool(name="async_tool")
async def my_async_tool(param: str) -> str:
    """异步工具实现"""
    return result
```

**工具构建器**：

```python
ToolBuilder("my_tool") \
    .with_description("描述") \
    .with_function(func) \
    .with_args_schema(schema) \
    .build()
```

##### registry.py - 工具注册表

**作用**：单例模式管理所有工具的注册和发现

**核心功能**：

```python
class ToolRegistry:
    """工具注册表（单例）"""
    
    # 注册工具
    def register(self, tool, category=None, override=False):
        
    # 注销工具
    def unregister(self, name) -> bool:
        
    # 获取工具
    def get(self, name) -> Optional[BaseTool]:
    def get_all(self) -> List[BaseTool]:
    def get_by_category(self, category) -> List[BaseTool]:
    
    # 搜索工具
    def search(self, query) -> List[BaseTool]:
        
    # 管理分类
    def get_categories(self) -> List[str]:
```

**使用示例**：

```python
# 全局注册表
from agent_framework.core.tools.registry import registry

# 注册工具
registry.register(my_tool, category="utility")

# 获取工具
tool = registry.get("tool_name")
all_tools = registry.get_all()
```

##### builtin.py - 内置工具

**作用**：提供常用内置工具

**内置工具列表**：

| 工具名 | 分类 | 功能 |
|--------|------|------|
| `web_search` | search | 网络搜索 |
| `calculator` | utility | 数学计算 |
| `get_current_time` | utility | 获取当前时间 |
| `json_parser` | utility | JSON解析 |
| `text_processor` | nlp | 文本处理（摘要/翻译/提取） |
| `database_query` | database | 数据库查询 |
| `http_request` | network | HTTP请求 |

**自动注册**：
```python
def register_builtin_tools():
    """应用启动时自动注册所有内置工具"""
    registry.register(web_search, category="search")
    registry.register(calculator, category="utility")
    # ...
```

---

#### 3.3.4 workflows/ - 工作流模块

##### base.py - 工作流基类

**作用**：定义工作流基类，封装LangGraph的核心功能

**核心功能**：

```python
class BaseWorkflow(ABC):
    """工作流基类"""
    
    # 初始化
    def __init__(self, state_class, checkpoint_enabled=True):
        self.state_class = state_class
        self.checkpoint_saver = MemorySaver()  # 内存检查点
        self._graph = None
        self._compiled_graph = None
    
    # 抽象方法
    @abstractmethod
    def build_graph(self) -> StateGraph:
        """构建工作流图（子类实现）"""
        
    # 编译工作流
    def compile(self) -> Runnable:
        graph = self.build_graph()
        if self.checkpoint_enabled:
            return graph.compile(checkpointer=self.checkpoint_saver)
        return graph.compile()
    
    # 执行方式
    async def ainvoke(self, input_state, config, thread_id):
        """异步执行"""
        
    def invoke(self, input_state, config, thread_id):
        """同步执行"""
        
    async def astream(self, input_state, config, thread_id):
        """流式执行"""
    
    # 状态管理
    def get_state(self, thread_id):
        """获取指定线程状态"""
        
    def get_state_history(self, thread_id):
        """获取状态历史"""
```

**链式调用**：
```python
workflow.add_node("node1", func1) \
        .add_edge("node1", "node2") \
        .add_conditional_edges("node2", router, {"a": "nodeA", "b": END})
```

##### presets.py - 预定义工作流

**作用**：提供常用的Agent工作流模板

**工作流类型**：

1. **ConversationalWorkflow - 对话型Agent**
   ```python
   # 流程图
   START → agent(LLM) → END
   
   # 使用场景：简单对话
   # 特点：单次调用，无循环
   ```

2. **ToolAgentWorkflow - 工具调用Agent**
   ```python
   # 流程图
   START → agent(判断) → tools(执行) → agent → ...
                    ↓
                   END
   
   # 使用场景：需要调用工具的任务
   # 特点：多轮对话，工具调用，迭代控制
   # 流程：
   # 1. Agent分析消息
   # 2. 判断是否需要调用工具
   # 3. 执行工具
   # 4. 将结果反馈给Agent
   # 5. 重复或结束
   ```

3. **ReActWorkflow - 推理-行动Agent**
   ```python
   # 流程图
   START → reasoning(思考) → action(执行) → reasoning → ...
                        ↓
                       END
   
   # 使用场景：复杂推理任务
   # 特点：显式的思考-行动循环
   # 流程：
   # 1. Thought: 思考下一步
   # 2. Action: 执行工具
   # 3. Observation: 观察结果
   # 4. 重复直到得出答案
   ```

**工作流执行示例**：

```python
# 创建工作流
workflow = ToolAgentWorkflow(
    tools=registry.get_all(),
    max_iterations=5
)

# 同步执行
result = workflow.invoke(
    {"messages": [{"role": "user", "content": "任务"}]},
    thread_id="session-123"
)

# 异步执行
result = await workflow.ainvoke(input_state, thread_id="session-123")

# 流式执行
async for event in workflow.astream(input_state, thread_id="session-123"):
    print(event)
```

---

#### 3.3.5 rag/ - RAG知识库模块

##### document_loaders.py - 文档加载器

**作用**：支持多种文档格式的加载和解析

**支持的文档类型**：

| 文件类型 | 扩展名 | 处理逻辑 |
|----------|--------|----------|
| Excel | .xlsx, .xls | 每行数据转换为一个文档 |
| PDF | .pdf | 按页提取文本 |
| Word | .docx, .doc | 提取文档内容 |
| CSV | .csv | 每行作为一个文档 |
| Markdown | .md | 按标题结构分片 |
| Text | .txt | 纯文本文件 |

**核心类**：

```python
class UniversalDocumentLoader:
    """通用文档加载器"""
    
    # 支持的加载器映射
    LOADERS = {
        '.txt': TextLoader,
        '.xlsx': ExcelLoader,
        '.xls': ExcelLoader,
        '.pdf': PDFLoader,
        '.docx': WordLoader,
        '.csv': CSVLoader,
        '.md': MarkdownLoader,
    }
    
    @classmethod
    def load(cls, file_path: str) -> List[Document]:
        """根据文件扩展名自动选择加载器"""
        
    @classmethod
    def load_directory(cls, directory: str, recursive: bool = True):
        """加载目录下的所有文档"""
```

**Excel文件处理逻辑**：

```
Excel文件
    ↓
读取所有工作表
    ↓
遍历每一行
    ↓
格式化为文本（字段名: 值）
    ↓
添加元数据（工作表名、行号）
    ↓
文本分片
    ↓
向量化存储
```

**Excel示例数据**：

| 产品名称 | 产品描述 | 价格 |
|----------|----------|------|
| iPhone 15 | 最新款智能手机 | 5999 |
| MacBook Pro | 专业级笔记本 | 12999 |

**转换后的Document对象**：

```python
Document(
    page_content="产品名称: iPhone 15\n产品描述: 最新款智能手机\n价格: 5999",
    metadata={
        "source": "products.xlsx",
        "file_type": "excel",
        "sheet_name": "Sheet1",
        "row_index": 0
    }
)
```

##### text_splitters.py - 文本分片器

**作用**：支持多种分片策略，将长文本分割为合适大小的片段

**分片策略**：

| 分片器类型 | 适用场景 | 说明 |
|-----------|---------|------|
| RecursiveCharacterTextSplitter | 普通文本 | 递归字符分片，按分隔符优先级分片 |
| CharacterTextSplitter | 简单文本 | 按指定分隔符分片 |
| TokenTextSplitter | Token控制 | 按Token数分片，精确控制token数量 |
| MarkdownHeaderTextSplitter | Markdown | 按Markdown标题结构分片 |
| HTMLHeaderTextSplitter | HTML | 按HTML标题结构分片 |
| LatexTextSplitter | LaTeX | 按LaTeX章节分片 |
| SemanticSimilaritySplitter | 语义分片 | 基于语义相似度分片 |

**分片配置参数**：

```python
class ChunkConfig:
    """分片配置"""
    chunk_size: int = 500           # 分片大小（字符数）
    chunk_overlap: int = 50         # 分片重叠大小
    length_function: Callable = len # 计算长度的函数
    separators: List[str] = None    # 分隔符列表
    model_name: str = "gpt-4"       # 用于token计数的模型
```

**分片大小建议**：

| 文档类型 | 建议chunk_size | 建议chunk_overlap |
|----------|----------------|-------------------|
| 技术文档 | 500-1000 | 50-100 |
| 法律文档 | 1000-1500 | 100-200 |
| 问答对 | 200-400 | 0-50 |
| 长篇文章 | 1000-2000 | 100-200 |

**智能分片器**：

```python
class SmartTextSplitter:
    """智能文本分片器 - 根据文档类型自动选择最佳分片策略"""
    
    def split(self, documents: List[Document]) -> List[Document]:
        """
        智能分片流程：
        1. 按文件类型分组
        2. 对不同类型使用不同分片策略
        3. Markdown → 按标题分片
        4. HTML → 按标签分片
        5. 其他 → 递归字符分片
        """
```

**使用示例**：

```python
from agent_framework.core.rag.text_splitters import create_text_splitter

# 创建Token分片器
splitter = create_text_splitter(
    splitter_type="token",
    chunk_size=1000,
    chunk_overlap=100,
    model_name="gpt-4"
)

# 分片文档
chunks = splitter.split_documents(documents)
```

##### knowledge_base.py - 知识库管理

**作用**：提供完整的知识库管理功能，包括创建、导入、检索等

**核心类**：

```python
class KnowledgeBase:
    """知识库管理类"""
    
    def __init__(
        self,
        kb_id: str,
        name: str,
        description: str = "",
        chunk_size: int = 500,
        chunk_overlap: int = 50,
        embedding_model: str = "BAAI/bge-m3"
    ):
        self.kb_id = kb_id
        self.name = name
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.embedding_model = embedding_model
    
    async def import_file(self, file_path: str, metadata: Dict = None) -> int:
        """
        导入单个文件
        
        流程：
        1. 加载文档（自动识别文件类型）
        2. 添加知识库元数据
        3. 分片（SmartTextSplitter）
        4. 向量化并存储
        """
        
    async def import_directory(self, directory: str, recursive: bool = True) -> int:
        """导入目录下的所有文件"""
        
    async def search(
        self,
        query: str,
        top_k: int = 5,
        use_rerank: bool = True,
        filter_metadata: Dict = None
    ) -> List[Dict]:
        """
        搜索知识库
        
        流程：
        1. 添加知识库过滤条件（kb_id）
        2. 向量相似度搜索（召回2k）
        3. Rerank重排（可选）
        4. 返回top_k结果
        """
```

**Excel导入流程详解**：

```
Excel文件处理流程
    ↓
读取所有工作表
    ↓
遍历每一行
    ↓
格式化为文本（字段名: 值）
    ↓
添加元数据（工作表名、行号）
    ↓
文本分片（SmartTextSplitter）
    ↓
向量化存储（BGE-M3）
```

**知识库搜索流程**：

```
用户查询
    ↓
添加知识库过滤条件（kb_id）
    ↓
向量化查询（BGE-M3）
    ↓
PGVector相似度搜索
    ↓
召回top_k * 2个候选
    ↓
BGE-Reranker重排
    ↓
返回top_k结果
```

**使用示例**：

```python
from agent_framework.core.rag.knowledge_base import kb_manager

# 创建知识库
kb = kb_manager.create_knowledge_base(
    name="产品知识库",
    description="存储产品相关文档",
    chunk_size=500,
    chunk_overlap=50
)

# 导入Excel文件
chunk_count = await kb.import_file(
    file_path="/path/to/products.xlsx",
    metadata={"category": "product"}
)

# 导入整个目录
chunk_count = await kb.import_directory(
    directory="/path/to/docs",
    recursive=True
)

# 检索知识
results = await kb.search(
    query="iPhone的价格是多少？",
    top_k=5,
    use_rerank=True
)

for result in results:
    print(f"内容: {result['content']}")
    print(f"分数: {result['score']}")
    print(f"来源: {result['metadata']['source']}")
```

**文档加载器详解**：

1. **Excel加载器 (ExcelLoader)**
   ```python
   # 每行数据转换为一个文档
   # 格式化：字段名: 值
   # 支持多工作表
   # 自动识别表头
   ```

2. **PDF加载器 (PDFLoader)**
   ```python
   # 使用PyPDFLoader
   # 按页提取文本
   # 添加页码元数据
   ```

3. **Word加载器 (WordLoader)**
   ```python
   # 使用Docx2txtLoader
   # 提取文档内容
   ```

4. **CSV加载器 (CSVLoader)**
   ```python
   # 每行作为一个文档
   # 自动识别表头
   # 格式化：列名: 值
   ```

**元数据建议**：

为文档添加有意义的元数据，便于后续过滤：

```python
metadata = {
    "category": "product",      # 分类
    "version": "v1.0",         # 版本
    "language": "zh",          # 语言
    "department": "sales",     # 部门
    "tags": ["重要", "常用"],   # 标签
    "author": "张三",          # 作者
    "created_at": "2024-01-01" # 创建时间
}
```

---

### 3.4 数据层 (db/)

**职责**：数据持久化、缓存管理、向量检索

#### 3.4.1 database.py - PostgreSQL连接

**作用**：管理PostgreSQL数据库连接，支持异步操作

**核心类**：

```python
class DatabaseManager:
    """数据库管理器（单例）"""
    
    # 初始化连接池
    async def initialize(self):
        self._engine = create_async_engine(
            settings.async_postgres_url,
            pool_size=10,        # 连接池大小
            max_overflow=20,     # 最大溢出连接
            pool_pre_ping=True   # 连接健康检查
        )
        self._session_factory = async_sessionmaker(
            self._engine,
            class_=AsyncSession,
            expire_on_commit=False
        )
    
    # 获取会话（上下文管理器）
    @asynccontextmanager
    async def get_session(self):
        async with self._session_factory() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise
```

**数据模型**：

| 表名 | 用途 | 关键字段 |
|------|------|----------|
| `conversation_sessions` | 会话记录 | id, user_id, created_at, metadata |
| `conversation_messages` | 会话消息 | id, session_id, role, content, created_at |
| `agent_execution_logs` | Agent执行日志 | id, session_id, agent_name, input_data, output_data, status |

**使用示例**：

```python
# 全局实例
from agent_framework.db.database import db_manager

# 初始化
await db_manager.initialize()

# 使用会话
async with db_manager.get_session() as session:
    # 执行数据库操作
    result = await session.execute(query)
```

#### 3.4.2 cache.py - Redis缓存

**作用**：管理Redis缓存，处理短期记忆和会话存储

**核心类**：

```python
class RedisCache:
    """Redis缓存管理器（单例）"""
    
    # 基础操作
    async def get(self, key) -> Optional[Any]:
        """获取缓存（自动反序列化）"""
        
    async def set(self, key, value, expire=None):
        """设置缓存（自动序列化）"""
        
    async def delete(self, key):
        """删除缓存"""
    
    # Hash操作
    async def hset(self, name, key, value):
    async def hget(self, name, key):
    async def hgetall(self, name):
    
    # List操作
    async def lpush(self, name, *values, maxlen=None):
    async def lrange(self, name, start=0, end=-1):
```

**会话存储**：

```python
class SessionStore:
    """会话存储管理"""
    
    def __init__(self, session_id):
        self.session_id = session_id
        self.key = f"session:{session_id}"
    
    # 消息管理
    async def add_message(self, role, content):
        """添加消息到历史（最多100条）"""
        
    async def get_messages(self, limit=20):
        """获取最近N条消息"""
    
    # 上下文管理
    async def set_context(self, context):
        """设置会话上下文"""
        
    async def get_context(self):
        """获取会话上下文"""
    
    # 清理
    async def clear(self):
        """清除会话所有数据"""
```

**数据结构**：

```
Redis Key结构：
- session:{session_id}:messages  → List[消息]
- session:{session_id}:context   → Dict[上下文]

消息格式：
{
    "role": "user/assistant/system",
    "content": "消息内容"
}

过期时间：默认3600秒（1小时）
```

#### 3.4.3 vector_store.py - 向量存储

**作用**：管理向量存储和检索，支持相似度搜索和重排

**核心类**：

```python
class VectorStore:
    """向量存储管理器"""
    
    # 初始化Embedding模型
    async def initialize(self):
        from langchain_huggingface import HuggingFaceEmbeddings
        self._embedding_model = HuggingFaceEmbeddings(
            model_name=settings.embedding_model,  # BAAI/bge-m3
            model_kwargs={"device": settings.embedding_device}
        )
    
    # 向量化
    def embed_text(self, text) -> List[float]:
        """单个文本向量化"""
        
    def embed_texts(self, texts) -> List[List[float]]:
        """批量文本向量化"""
    
    # 文档管理
    async def add_document(self, doc_id, content, metadata):
        """添加单个文档"""
        
    async def add_documents(self, documents):
        """批量添加文档"""
    
    # 搜索
    async def similarity_search(self, query, k=5, filter_metadata=None):
        """相似度搜索（余弦相似度）"""
        
    async def delete_document(self, doc_id):
        """删除文档"""
```

**数据库表结构**：

```sql
CREATE TABLE document_embeddings (
    id VARCHAR(36) PRIMARY KEY,
    content TEXT NOT NULL,
    embedding VECTOR(1024),  -- BGE-M3向量维度
    metadata JSONB,
    source VARCHAR(255),
    score FLOAT
);

-- 向量索引（IVFFlat）
CREATE INDEX ix_embedding ON document_embeddings
USING ivfflat (embedding vector_cosine_ops)
WITH (lists = 100);
```

**Reranker**：

```python
class Reranker:
    """重排器"""
    
    async def initialize(self):
        from FlagEmbedding import FlagReranker
        self._model = FlagReranker(
            settings.rerank_model,  # BAAI/bge-reranker-v2-m3
            use_fp16=True
        )
    
    def rerank(self, query, documents, top_k=5):
        """重排文档"""
        # 1. 计算query-doc相似度分数
        # 2. 按分数降序排列
        # 3. 返回top_k结果
```

**搜索流程**：

```
用户查询 → Embedding向量化 → 向量相似度搜索(召回2k) → Rerank重排(精选k) → 返回结果
```

---

### 3.5 工具函数层 (utils/)

**职责**：提供通用工具函数

#### security.py - 安全脱敏

**作用**：基于Presidio实现PII检测与脱敏

**核心类**：

```python
class SecurityManager:
    """安全管理器（单例）"""
    
    def initialize(self):
        self._analyzer = AnalyzerEngine()
        self._anonymizer = AnonymizerEngine()
    
    # PII检测
    def analyze(self, text, language="en"):
        """分析文本中的敏感信息"""
        # 返回：[{entity_type, start, end, score, text}]
    
    # PII脱敏
    def anonymize(self, text, language="en"):
        """脱敏处理"""
        # 返回：{text: "脱敏后文本", items: [...]}
    
    # 便捷方法
    def mask_sensitive_data(self, text):
        """掩码敏感数据"""
        
    def detect_pii(self, text) -> bool:
        """检测是否包含PII"""
        
    def get_pii_types(self, text) -> List[str]:
        """获取PII类型列表"""
```

**便捷函数**：

```python
# 脱敏文本
safe_text = anonymize_text("我的电话是13800138000")

# 检测PII
has_pii = contains_pii("我的身份证号是...")

# 获取PII类型
pii_types = get_pii_types(text)  # ["PHONE_NUMBER", "EMAIL"]
```

**支持的PII类型**：
- PHONE_NUMBER（电话号码）
- EMAIL_ADDRESS（邮箱地址）
- CREDIT_CARD（信用卡号）
- PERSON（人名）
- LOCATION（位置）
- DATE_TIME（日期时间）
- 等等...

---

## 四、应用入口 (main.py)

**职责**：FastAPI应用入口，生命周期管理

**关键功能**：

```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动
    await db_manager.initialize()    # 初始化数据库
    await redis_cache.initialize()   # 初始化Redis
    yield
    # 关闭
    await db_manager.close()
    await redis_cache.close()

# 创建应用
app = FastAPI(
    title="Agent Framework",
    version="1.0.0",
    lifespan=lifespan
)

# CORS配置
app.add_middleware(CORSMiddleware, ...)

# 注册路由
app.include_router(api_router, prefix="/api/v1")
```

**启动方式**：

```bash
# 方式1：直接运行
python -m agent_framework.main

# 方式2：uvicorn
uvicorn agent_framework.main:app --host 0.0.0.0 --port 8000
```

---

## 五、数据流与处理流程

### 5.1 对话流程

```
用户请求
    ↓
API层(routes.py)
    ↓
创建SessionStore(session_id)
    ↓
创建Workflow(ConversationalWorkflow)
    ↓
构建StateGraph
    ↓
调用LLM(OpenAI/Anthropic)
    ↓
生成响应
    ↓
保存消息到Redis
    ↓
返回响应给用户
```

### 5.2 工具调用Agent流程

```
用户任务
    ↓
创建ToolAgentWorkflow
    ↓
构建流程图：
    agent → (判断) → tools → agent → ...
                  ↓
                 END
    ↓
Agent分析任务
    ↓
决定调用哪个工具
    ↓
执行工具
    ↓
观察结果
    ↓
继续或结束
    ↓
返回最终结果
```

### 5.3 向量搜索流程

```
用户查询
    ↓
初始化Embedding模型
    ↓
文本向量化(query → vector)
    ↓
PostgreSQL向量搜索(余弦相似度)
    ↓
召回top_k*2个文档
    ↓
Reranker重排
    ↓
返回top_k结果
```

---

## 六、设计模式与最佳实践

### 6.1 设计模式

| 模式 | 应用位置 | 说明 |
|------|----------|------|
| 单例模式 | DatabaseManager, RedisCache, ToolRegistry | 全局唯一实例 |
| 工厂模式 | LLMFactory | 创建不同LLM适配器 |
| 抽象工厂 | BaseLLMAdapter | 统一LLM接口 |
| 装饰器模式 | @tool, @async_tool | 快速创建工具 |
| 模板方法 | BaseWorkflow.build_graph() | 子类实现具体逻辑 |
| 策略模式 | 不同Workflow实现 | 不同执行策略 |

### 6.2 最佳实践

1. **异步优先**：所有I/O操作使用async/await
2. **依赖注入**：通过全局实例注入依赖
3. **配置分离**：环境变量与代码分离
4. **类型提示**：使用Pydantic和TypedDict
5. **错误处理**：统一的异常处理机制
6. **日志记录**：关键操作记录日志

---

## 七、扩展指南

### 7.1 添加新LLM提供商

```python
# 1. 创建适配器
class NewProviderAdapter(BaseLLMAdapter):
    def get_model(self) -> BaseChatModel:
        return NewProviderChatModel(...)

# 2. 注册到工厂
LLMFactory.register_adapter("new_provider", NewProviderAdapter)

# 3. 使用
llm = get_llm(provider="new_provider")
```

### 7.2 添加新工具

```python
# 方式1：装饰器
@tool(name="my_tool", category="custom")
def my_tool(param: str) -> str:
    """工具描述"""
    return result

# 方式2：注册
from agent_framework.core.tools.registry import registry
registry.register(my_tool, category="custom")
```

### 7.3 添加新工作流

```python
class MyWorkflow(BaseWorkflow):
    def build_graph(self) -> StateGraph:
        graph = StateGraph(self.state_class)
        # 添加节点、边...
        return graph
```

### 7.4 集成MCP服务器

```python
from agent_framework.core.mcp.manager import mcp_manager

# 注册MCP服务器
mcp_manager.register_server(
    name="filesystem",
    command="npx",
    args=["-y", "@modelcontextprotocol/server-filesystem", "/path"]
)

# 连接并使用
await mcp_manager.connect("filesystem")
result = await mcp_manager.call_tool("read_file", {"path": "/test.txt"})
```

### 7.5 注册Skill技能

```python
from agent_framework.core.skills.manager import skill

# 使用装饰器注册
@skill(
    name="weather_query",
    description="查询天气信息",
    trigger_keywords=["天气", "weather"],
    priority=10
)
async def query_weather(query: str, **kwargs):
    return {"temperature": "25°C"}

# 自动匹配并执行
from agent_framework.core.skills.executor import SkillExecutor
result = await SkillExecutor.execute_by_query("今天天气怎么样？")
```

---

## 八、部署建议

### 8.1 环境要求

- Python 3.10+
- PostgreSQL 14+ (with pgvector)
- Redis 6.0+
- 8GB+ RAM
- GPU (可选，用于Embedding加速)

### 8.2 配置检查清单

- [ ] 设置OPENAI_API_KEY
- [ ] 配置PostgreSQL连接信息
- [ ] 配置Redis连接信息
- [ ] 设置LANGSMITH_API_KEY（可选）
- [ ] 调整AGENT_MAX_ITERATIONS
- [ ] 配置Embedding设备（cpu/cuda）

---

## 九、总结

本框架采用清晰的分层架构：

- **API层**：处理HTTP请求，定义数据模型
- **配置层**：管理环境配置，统一日志
- **核心层**：实现Agent、LLM、工具、工作流
- **数据层**：数据库、缓存、向量存储
- **工具层**：安全脱敏等通用功能

核心特性：
- ✅ 支持多种LLM提供商（OpenAI、Anthropic）
- ✅ 灵活的Agent工作流（对话型、工具调用、ReAct）
- ✅ 完善的工具注册机制
- ✅ 向量检索与重排
- ✅ 会话管理与状态持久化
- ✅ 安全脱敏
- ✅ 异步高性能
- ✅ 流式响应支持

适用场景：
- 智能客服
- 知识问答
- 任务执行
- 数据分析
- 自动化工作流
