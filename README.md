# Enterprise Agent Framework

基于同级 `ai_test` 标准工程改造的通用企业级智能体框架。物料分类智能体是第一个落地的业务 Agent，后续可以按同一目录和路由规范继续新增其他 Agent。

本工程保留示例框架中的 API、RAG、Model Gateway、MCP、Skill、Tool、Workflow 等通用骨架，并在 `business/material_classification` 中新增物料分类场景所需的结构化知识库写入、检索补全和目标 Excel 导出能力。

## 核心能力

- 通过 API 或 CLI 创建本地知识库。
- 将物料 Excel 按 `excel-row-v1` 策略写入知识库。
- 一个 Excel 行保持为一个 chunk，避免字段被普通文本分片切散。
- chunk 同时保存可检索文本、结构化字段字典和强 metadata。
- 基于通用 DAG Pipeline 执行“模板解析 -> 知识库检索 -> 字段补全 -> 人工介入判断 -> Excel 导出”。
- 根据目标模板字段检索并补全，导出 Excel 结果、异常明细和统计。
- 未补全字段保持空值，并通过 `missing_fields`、`intervention_reasons` 提醒用户介入。
- 当前按单机部署设计，默认使用本地 JSON 知识库，不强依赖容器。

## 项目结构

```text
agent_framework/
  api/material_classification_routes.py
  business/material_classification/
    chunker.py
    excel_io.py
    field_mapping.py
    local_store.py
    pipeline.py
    service.py
    template.py
  core/workflows/base.py
  agent_cli.py
docs/development/MATERIAL_CLASSIFICATION_AGENT.md
scripts/validate_real_sample.py
```

## 本地验证

安装依赖后运行核心验证：

```bash
pip install -r requirements.txt
```

```bash
make compile
make test
make validate-real
```

真实样例验证结果：

```text
chunk_count=308
rows=30
fields=22
exceptions=17
chunk_strategy=excel-row-v1
```

## API

启动服务：

```bash
uvicorn agent_framework.main:app --host 0.0.0.0 --port 8000
```

物料分类 Agent 入口：

- `POST /api/v1/agents/material-classification/knowledge-bases`
- `GET /api/v1/agents/material-classification/knowledge-bases`
- `POST /api/v1/agents/material-classification/knowledge-bases/{kb_id}/chunks/upload`
- `POST /api/v1/agents/material-classification/knowledge-bases/{kb_id}/search`
- `POST /api/v1/agents/material-classification/knowledge-bases/{kb_id}/complete`
- `GET /api/v1/agents/material-classification/download?path=...`

详细说明见 [MATERIAL_CLASSIFICATION_AGENT.md](docs/development/MATERIAL_CLASSIFICATION_AGENT.md)。
