# RAG知识库使用指南

## 一、功能概述

RAG知识库模块提供完整的知识库管理功能，支持：

- **多格式文档导入**：Excel、PDF、Word、CSV、Markdown、TXT等
- **智能文本分片**：按字符、Token、语义等多种分片策略
- **向量检索**：基于PGVector的高效向量检索
- **重排序优化**：使用BGE-Reranker提升检索精度

## 二、快速开始

### 1. 创建知识库

```bash
curl -X POST "http://localhost:8000/api/v1/knowledge-base/create" \
  -F "name=产品知识库" \
  -F "description=存储产品相关文档" \
  -F "chunk_size=500" \
  -F "chunk_overlap=50"
```

**响应示例：**
```json
{
  "message": "知识库创建成功",
  "kb_id": "550e8400-e29b-41d4-a716-446655440000",
  "name": "产品知识库",
  "stats": {
    "kb_id": "550e8400-e29b-41d4-a716-446655440000",
    "name": "产品知识库",
    "document_count": 0,
    "chunk_count": 0,
    "chunk_size": 500
  }
}
```

### 2. 导入Excel文件

```bash
curl -X POST "http://localhost:8000/api/v1/knowledge-base/{kb_id}/import/file" \
  -F "file_path=/path/to/products.xlsx" \
  -F 'metadata={"category": "product"}'
```

**Excel文件处理逻辑：**
- 每行数据转换为一个文档
- 自动识别表头作为字段名
- 格式化为 `字段名: 值` 的形式

**示例Excel数据：**

| 产品名称 | 产品描述 | 价格 |
|----------|----------|------|
| iPhone 15 | 最新款智能手机 | 5999 |
| MacBook Pro | 专业级笔记本 | 12999 |

**转换后的文档内容：**
```
产品名称: iPhone 15
产品描述: 最新款智能手机
价格: 5999
```

### 3. 上传文件

```bash
curl -X POST "http://localhost:8000/api/v1/knowledge-base/{kb_id}/import/upload" \
  -F "file=@/path/to/document.pdf" \
  -F 'metadata={"source": "user_upload"}'
```

### 4. 导入整个目录

```bash
curl -X POST "http://localhost:8000/api/v1/knowledge-base/{kb_id}/import/directory" \
  -F "directory=/path/to/documents" \
  -F "recursive=true"
```

### 5. 知识检索

```bash
curl -X POST "http://localhost:8000/api/v1/knowledge-base/{kb_id}/search" \
  -F "query=iPhone的价格是多少？" \
  -F "top_k=5" \
  -F "use_rerank=true"
```

**响应示例：**
```json
{
  "kb_id": "550e8400-e29b-41d4-a716-446655440000",
  "query": "iPhone的价格是多少？",
  "total": 3,
  "results": [
    {
      "id": "chunk-001",
      "content": "产品名称: iPhone 15\n产品描述: 最新款智能手机\n价格: 5999",
      "metadata": {
        "file_type": "excel",
        "source": "products.xlsx",
        "sheet_name": "Sheet1",
        "row_index": 0
      },
      "score": 0.95,
      "rerank_score": 0.92
    }
  ]
}
```

## 三、支持的文件类型

| 文件类型 | 扩展名 | 说明 |
|----------|--------|------|
| Excel | .xlsx, .xls | 每行作为一个文档 |
| PDF | .pdf | 按页分片 |
| Word | .docx, .doc | 提取文本内容 |
| CSV | .csv | 每行作为一个文档 |
| Markdown | .md, .markdown | 按标题结构分片 |
| Text | .txt | 纯文本文件 |

**查看支持的文件类型：**
```bash
curl -X GET "http://localhost:8000/api/v1/knowledge-base/supported-file-types"
```

## 四、文本分片策略

### 4.1 分片配置参数

- **chunk_size**: 分片大小（字符数或Token数）
- **chunk_overlap**: 分片重叠大小，确保上下文连续性

### 4.2 智能分片

系统会根据文件类型自动选择最佳分片策略：

| 文件类型 | 分片策略 |
|----------|----------|
| Markdown | 按标题层级分片 |
| HTML | 按HTML标签分片 |
| LaTeX | 按LaTeX章节分片 |
| 其他 | 递归字符分片 |

### 4.3 自定义分片

可以通过代码直接调用：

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
from langchain_core.documents import Document
docs = [Document(page_content="长文本内容...")]
chunks = splitter.split_documents(docs)
```

## 五、Python代码示例

### 5.1 创建并导入文档

```python
from agent_framework.core.rag.knowledge_base import kb_manager
import asyncio

async def main():
    # 创建知识库
    kb = kb_manager.create_knowledge_base(
        name="技术文档库",
        description="存储技术文档",
        chunk_size=500,
        chunk_overlap=50
    )
    
    # 导入Excel文件
    chunk_count = await kb.import_file(
        file_path="/path/to/tech_docs.xlsx",
        metadata={"category": "tech"}
    )
    print(f"导入了 {chunk_count} 个chunk")
    
    # 导入整个目录
    chunk_count = await kb.import_directory(
        directory="/path/to/docs",
        recursive=True
    )
    print(f"导入了 {chunk_count} 个chunk")
    
    # 检索知识
    results = await kb.search(
        query="如何配置API？",
        top_k=5,
        use_rerank=True
    )
    
    for result in results:
        print(f"内容: {result['content'][:100]}...")
        print(f"分数: {result['score']}")
        print(f"来源: {result['metadata']['source']}")
        print("-" * 50)

asyncio.run(main())
```

### 5.2 直接加载文档

```python
from agent_framework.core.rag.document_loaders import UniversalDocumentLoader
from langchain_core.documents import Document

# 加载单个文件
documents = UniversalDocumentLoader.load("/path/to/file.xlsx")

# 加载目录
documents = UniversalDocumentLoader.load_directory(
    directory="/path/to/docs",
    recursive=True
)

# 手动导入到知识库
from agent_framework.core.rag.knowledge_base import kb_manager

kb = kb_manager.get_knowledge_base("kb_id")
await kb.import_documents(documents, metadata={"source": "manual"})
```

## 六、Excel文件处理详解

### 6.1 处理流程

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

### 6.2 示例

**原始Excel数据：**

| 姓名 | 年龄 | 职业 |
|------|------|------|
| 张三 | 28 | 工程师 |
| 李四 | 35 | 设计师 |

**处理后的文档：**

```python
# 第一行
Document(
    page_content="姓名: 张三\n年龄: 28\n职业: 工程师",
    metadata={
        "source": "users.xlsx",
        "file_type": "excel",
        "sheet_name": "Sheet1",
        "row_index": 0
    }
)

# 第二行
Document(
    page_content="姓名: 李四\n年龄: 35\n职业: 设计师",
    metadata={
        "source": "users.xlsx",
        "file_type": "excel",
        "sheet_name": "Sheet1",
        "row_index": 1
    }
)
```

## 七、最佳实践

### 7.1 分片大小建议

| 文档类型 | 建议chunk_size | 建议chunk_overlap |
|----------|----------------|-------------------|
| 技术文档 | 500-1000 | 50-100 |
| 法律文档 | 1000-1500 | 100-200 |
| 问答对 | 200-400 | 0-50 |
| 长篇文章 | 1000-2000 | 100-200 |

### 7.2 元数据建议

为文档添加有意义的元数据，便于后续过滤：

```python
metadata = {
    "category": "product",      # 分类
    "version": "v1.0",         # 版本
    "language": "zh",          # 语言
    "department": "sales",     # 部门
    "tags": ["重要", "常用"]    # 标签
}
```

### 7.3 检索优化

- 使用Rerank提高精度
- 合理设置top_k值
- 使用元数据过滤缩小搜索范围

```python
results = await kb.search(
    query="查询内容",
    top_k=10,
    use_rerank=True,
    filter_metadata={"category": "product"}  # 只搜索产品类文档
)
```

## 八、API接口列表

| 接口 | 方法 | 说明 |
|------|------|------|
| `/api/v1/knowledge-base/create` | POST | 创建知识库 |
| `/api/v1/knowledge-base/list` | GET | 列出所有知识库 |
| `/api/v1/knowledge-base/{kb_id}` | GET | 获取知识库详情 |
| `/api/v1/knowledge-base/{kb_id}` | DELETE | 删除知识库 |
| `/api/v1/knowledge-base/{kb_id}/import/file` | POST | 导入文件 |
| `/api/v1/knowledge-base/{kb_id}/import/upload` | POST | 上传文件 |
| `/api/v1/knowledge-base/{kb_id}/import/directory` | POST | 导入目录 |
| `/api/v1/knowledge-base/{kb_id}/search` | POST | 搜索知识库 |
| `/api/v1/knowledge-base/supported-file-types` | GET | 支持的文件类型 |
