# RAG知识库模块更新说明

## 新增模块概述

已在智能体框架中新增完整的RAG知识库模块，提供以下功能：

- ✅ 多格式文档导入（Excel、PDF、Word、CSV、Markdown、TXT）
- ✅ 智能文本分片（字符、Token、语义等多种策略）
- ✅ 向量检索与重排（BGE-M3 + BGE-Reranker）
- ✅ 知识库管理（创建、导入、检索、删除）
- ✅ 完整的API接口

## 模块文件列表

### 核心模块 (core/rag/)

1. **document_loaders.py** (304行)
   - 支持Excel、PDF、Word、CSV、Markdown、TXT等格式
   - UniversalDocumentLoader自动识别文件类型
   - Excel处理：每行转换为一个文档，格式化为"字段名: 值"

2. **text_splitters.py** (387行)
   - 7种分片策略
   - SmartTextSplitter智能选择分片策略
   - 支持自定义chunk_size和chunk_overlap

3. **knowledge_base.py** (354行)
   - KnowledgeBase类管理知识库
   - KnowledgeBaseManager管理多个知识库
   - 支持文件导入、目录导入、知识检索

### API接口 (api/)

4. **rag_routes.py** (331行)
   - 9个RAG知识库相关API接口
   - 完整的CRUD操作
   - 支持文件上传和批量导入

### 依赖包更新 (requirements.txt)

新增依赖：
- pandas==2.2.3
- openpyxl==3.1.5
- pypdf==5.1.0
- docx2txt==0.8
- langchain-huggingface==0.1.2

### 使用文档 (docs/)

5. **RAG_USAGE.md** (346行)
   - 完整的使用指南
   - API接口示例
   - Python代码示例
   - 最佳实践建议

## 架构文档更新

已更新ARCHITECTURE.md，新增以下章节：

### 1. 项目目录结构

新增：
- `core/rag/` - RAG知识库模块
  - document_loaders.py
  - text_splitters.py
  - knowledge_base.py
- `api/rag_routes.py` - RAG知识库路由
- `docs/RAG_USAGE.md` - 使用文档

### 2. 核心层章节 (3.3.5 rag/)

详细说明了：
- 文档加载器的处理逻辑
- Excel文件转换流程
- 文本分片策略
- 智能分片器实现
- 知识库管理类
- 导入和检索流程

### 3. API层章节 (3.2.3 rag_routes.py)

详细说明了：
- 9个RAG知识库API接口
- 每个接口的参数和响应格式
- Excel导入示例
- 知识检索示例

## Excel导入详细流程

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
文本分片（SmartTextSplitter）
    ↓
向量化存储（BGE-M3）
```

## 知识检索流程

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

## 快速开始示例

### 1. 创建知识库

```bash
curl -X POST "http://localhost:8000/api/v1/knowledge-base/create" \
  -F "name=产品知识库" \
  -F "chunk_size=500" \
  -F "chunk_overlap=50"
```

### 2. 导入Excel文件

```bash
curl -X POST "http://localhost:8000/api/v1/knowledge-base/{kb_id}/import/file" \
  -F "file_path=/path/to/products.xlsx"
```

### 3. 知识检索

```bash
curl -X POST "http://localhost:8000/api/v1/knowledge-base/{kb_id}/search" \
  -F "query=iPhone的价格是多少？" \
  -F "top_k=5"
```

## Python代码示例

```python
from agent_framework.core.rag.knowledge_base import kb_manager
import asyncio

async def main():
    # 创建知识库
    kb = kb_manager.create_knowledge_base(
        name="产品知识库",
        chunk_size=500,
        chunk_overlap=50
    )
    
    # 导入Excel文件
    chunk_count = await kb.import_file("/path/to/products.xlsx")
    
    # 检索知识
    results = await kb.search(
        query="iPhone的价格是多少？",
        top_k=5,
        use_rerank=True
    )
    
    for result in results:
        print(f"内容: {result['content']}")
        print(f"分数: {result['score']}")

asyncio.run(main())
```

## 支持的文件类型

| 文件类型 | 扩展名 | 处理逻辑 |
|----------|--------|----------|
| Excel | .xlsx, .xls | 每行数据转换为一个文档 |
| PDF | .pdf | 按页提取文本 |
| Word | .docx, .doc | 提取文档内容 |
| CSV | .csv | 每行作为一个文档 |
| Markdown | .md | 按标题结构分片 |
| Text | .txt | 纯文本文件 |

## 分片策略

| 分片器类型 | 适用场景 | 说明 |
|-----------|---------|------|
| RecursiveCharacterTextSplitter | 普通文本 | 递归字符分片 |
| TokenTextSplitter | Token控制 | 按Token数分片 |
| MarkdownHeaderTextSplitter | Markdown | 按标题结构分片 |
| HTMLHeaderTextSplitter | HTML | 按HTML标题分片 |
| SemanticSimilaritySplitter | 语义分片 | 基于语义相似度 |

## API接口列表

| 接口 | 方法 | 功能 |
|------|------|------|
| `/api/v1/knowledge-base/create` | POST | 创建知识库 |
| `/api/v1/knowledge-base/list` | GET | 列出所有知识库 |
| `/api/v1/knowledge-base/{kb_id}` | GET | 获取知识库详情 |
| `/api/v1/knowledge-base/{kb_id}` | DELETE | 删除知识库 |
| `/api/v1/knowledge-base/{kb_id}/import/file` | POST | 导入文件 |
| `/api/v1/knowledge-base/{kb_id}/import/upload` | POST | 上传文件 |
| `/api/v1/knowledge-base/{kb_id}/import/directory` | POST | 导入目录 |
| `/api/v1/knowledge-base/{kb_id}/search` | POST | 知识检索 |
| `/api/v1/knowledge-base/supported-file-types` | GET | 支持的文件类型 |

## 更新总结

本次更新为智能体框架新增了完整的RAG知识库功能，包括：

1. **文档处理能力**：支持多种格式文档的加载和解析
2. **智能分片**：提供多种分片策略，自动选择最佳方案
3. **知识管理**：完整的知识库CRUD操作
4. **高效检索**：向量检索 + Rerank重排，提升检索精度
5. **API接口**：提供9个RESTful API接口
6. **详细文档**：包含使用指南和最佳实践

所有新增代码已集成到现有架构中，与LangChain 1.3.x和LangGraph 1.2.x完全兼容。
