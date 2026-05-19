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

## DAG Pipeline

当前补全流程已经从服务层脚本式逻辑升级为通用 DAG Pipeline：

- 通用底座：`agent_framework.core.workflows.base.BaseDAGPipeline`
- 业务 Pipeline：`agent_framework.business.material_classification.pipeline.MaterialClassificationPipeline`
- 服务入口：`MaterialClassificationAgent.complete`

物料补全 DAG 顺序：

1. `load_target_template`：读取目标 Excel 模板字段。
2. `load_material_chunks`：从知识库读取候选物料 chunk，支持按物料号过滤和 limit。
3. `retrieve_and_complete`：优先使用结构化 chunk 字段，缺失时按物料号 + 字段名检索知识库。
4. `evaluate_intervention`：统计未补全字段，生成需要人工介入的提醒。
5. `export_excel`：导出补全结果、异常明细和统计 sheet。

字段未补全时不会写入错误默认值，目标 Excel 对应字段保持空值，同时：

- `异常明细` sheet 记录物料编号、字段、原因和建议。
- API/CLI 返回 `requires_human_intervention=true`。
- API/CLI 返回 `missing_fields` 和 `intervention_reasons`，便于前端提示用户介入。

因此两个样例流程都会走同一条知识库检索管道：

- 已有知识库 -> 补全目标 Excel -> 导出结果。
- 先上传附件/源 Excel -> 写入知识库 chunk -> 检索补全 -> 导出结果。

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
