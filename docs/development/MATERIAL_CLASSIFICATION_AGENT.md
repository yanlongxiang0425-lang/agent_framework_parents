# Material Classification Agent

## 需求复述

本工程基于 `ai_test` 示例工程继续开发，定位是通用企业级智能体框架。物料分类智能体是第一个业务 Agent，核心目标是补齐物料 Excel 场景：

- Excel 知识文件通过接口或 CLI 写入知识库。
- 写入时使用结构化 chunk，不使用普通字符分片切开一行物料数据。
- 检索时优先按物料编号、旧物料号、字段名和 sheet 元数据匹配。
- 根据目标模板字段从知识库检索并补全，最后导出目标 Excel。
- 当前只考虑单机部署，不引入容器部署。

## 与示例工程能力对比

| 能力 | ai_test 示例工程 | 本工程处理 |
|---|---|---|
| FastAPI 框架 | 已有 | 复用 |
| RAG 知识库抽象 | 已有 PGVector 版本 | 新增单机 JSON 知识库，便于本地部署 |
| 通用 ExcelLoader | 已有 | 保留，但物料补全不使用普通文本分片 |
| 物料 Excel chunk 策略 | 缺失 | 新增 `excel-row-v1` |
| 目标模板解析 | 缺失 | 新增 `TargetTemplateAnalyzer` |
| 检索补全导出 Excel | 缺失 | 新增 `MaterialClassificationAgent.complete` |
| Tool/MCP/Skill/Model Gateway | 已有 | 保留示例工程能力，不重复改造 |
| 容器部署 | 示例有离线包文档 | 本阶段不新增容器方案 |

## Chunk 策略

`excel-row-v1` 的原则：

1. 一个 Excel 行就是一个 chunk，不按字符长度二次切分。
2. chunk content 保存可读的 `字段: 值` 文本。
3. chunk structured 保存完整结构化行，供补全时精确取值。
4. metadata 保存：
   - `source_file`
   - `sheet_name`
   - `row_index`
   - `row_type`
   - `material_code`
   - `old_material_code`
   - `fields`
   - `normalized_fields`

这样可以避免普通 RAG 分片把一个物料的字段拆散，导致字段补全串行、错行或漏填。

## CLI 示例

```bash
PYTHONPATH=. python -m agent_framework.agent_cli create-kb --name material-tv

PYTHONPATH=. python -m agent_framework.agent_cli import-excel \
  --kb-id <kb_id> \
  --file "../AI物料测试/试点物料 AI/IOT PLM TV整机-TV成品-TV整机  100201.xls"

PYTHONPATH=. python -m agent_framework.agent_cli complete \
  --kb-id <kb_id> \
  --template-file "../AI物料测试/试点物料 AI/10整机-TV成品-TV整机 目标模板.xlsx" \
  --output-file "data/outputs/material_completion_result.xlsx" \
  --limit 30
```

## API 入口

- `POST /api/v1/agents/material-classification/knowledge-bases`
- `GET /api/v1/agents/material-classification/knowledge-bases`
- `POST /api/v1/agents/material-classification/knowledge-bases/{kb_id}/chunks/upload`
- `POST /api/v1/agents/material-classification/knowledge-bases/{kb_id}/search`
- `POST /api/v1/agents/material-classification/knowledge-bases/{kb_id}/complete`
- `GET /api/v1/agents/material-classification/download?path=...`
