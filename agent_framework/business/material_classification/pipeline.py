from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, MutableMapping

import pandas as pd

from agent_framework.business.material_classification.excel_io import ExcelResultWriter
from agent_framework.business.material_classification.field_mapping import map_target_field
from agent_framework.business.material_classification.local_store import LocalKnowledgeStore
from agent_framework.business.material_classification.models import (
    CompletionIssue,
    CompletionRequest,
    CompletionResult,
    MaterialChunk,
    TargetField,
)
from agent_framework.business.material_classification.template import TargetTemplateAnalyzer
from agent_framework.core.workflows.base import BaseDAGPipeline


class MaterialClassificationPipeline(BaseDAGPipeline):
    """DAG pipeline for material classification completion from a knowledge base."""

    pipeline_name = "material_classification_completion"

    def __init__(
        self,
        store: LocalKnowledgeStore,
        analyzer: TargetTemplateAnalyzer,
        writer: ExcelResultWriter,
    ) -> None:
        super().__init__()
        self.store = store
        self.analyzer = analyzer
        self.writer = writer

    def build_pipeline(self) -> None:
        self.add_pipeline_node(
            "load_target_template",
            self._load_target_template,
            "Read target Excel template fields",
        )
        self.add_pipeline_node(
            "load_material_chunks",
            self._load_material_chunks,
            "Load candidate material chunks from the knowledge base",
        )
        self.add_pipeline_node(
            "retrieve_and_complete",
            self._retrieve_and_complete,
            "Complete target fields by structured chunk values and knowledge retrieval",
        )
        self.add_pipeline_node(
            "evaluate_intervention",
            self._evaluate_intervention,
            "Mark missing fields that need user review",
        )
        self.add_pipeline_node(
            "export_excel",
            self._export_excel,
            "Export completed rows, issue details, and run statistics",
        )
        self.set_entrypoint("load_target_template")
        self.add_pipeline_edge("load_target_template", "load_material_chunks")
        self.add_pipeline_edge("load_material_chunks", "retrieve_and_complete")
        self.add_pipeline_edge("retrieve_and_complete", "evaluate_intervention")
        self.add_pipeline_edge("evaluate_intervention", "export_excel")

    def invoke_completion(self, request: CompletionRequest) -> CompletionResult:
        run = self.invoke({"request": request})
        state = run.state
        issues: List[CompletionIssue] = state.get("issues", [])
        fields: List[TargetField] = state.get("fields", [])
        output_rows: List[Dict[str, str]] = state.get("output_rows", [])

        missing_fields = [
            {
                "material_code": issue.material_code,
                "field": issue.field,
                "reason": issue.reason,
                "suggestion": issue.suggestion,
            }
            for issue in issues
        ]
        metrics = {
            **run.metrics,
            "chunk_strategy": "excel-row-v1",
            "knowledge_chunks": len(state.get("material_chunks", [])),
            "target_fields": len(fields),
            "output_rows": len(output_rows),
        }
        return CompletionResult(
            output=request.output_file,
            rows=len(output_rows),
            fields=len(fields),
            exceptions=len(issues),
            metrics=metrics,
            requires_human_intervention=run.requires_human_intervention,
            intervention_reasons=run.intervention_reasons,
            missing_fields=missing_fields,
            pipeline={"name": self.pipeline_name, "steps": state.get("pipeline_steps", [])},
        )

    def evaluate_human_intervention(self, state: MutableMapping[str, Any]) -> List[str]:
        issues: List[CompletionIssue] = state.get("issues", [])
        if not issues:
            return []
        material_count = len({issue.material_code for issue in issues if issue.material_code})
        return [
            (
                f"{len(issues)} fields across {material_count or 'unknown'} material rows "
                "were not completed and should be reviewed manually"
            )
        ]

    def collect_metrics(self, state: MutableMapping[str, Any]) -> Dict[str, Any]:
        metrics = super().collect_metrics(state)
        metrics.update(
            {
                "pipeline_name": self.pipeline_name,
                "pipeline_engine": "langgraph-compatible-dag",
                "issue_count": len(state.get("issues", [])),
                "material_candidates": len(state.get("material_chunks", [])),
            }
        )
        return metrics

    def _load_target_template(self, state: MutableMapping[str, Any]) -> Dict[str, Any]:
        request: CompletionRequest = state["request"]
        fields = self.analyzer.extract_target_fields(request.template_file)
        return {"fields": fields}

    def _load_material_chunks(self, state: MutableMapping[str, Any]) -> Dict[str, Any]:
        request: CompletionRequest = state["request"]
        material_chunks = self.store.list_chunks(request.kb_id, row_type="material_record")
        if request.material_codes:
            wanted = set(request.material_codes)
            material_chunks = [
                chunk
                for chunk in material_chunks
                if chunk.metadata.get("material_code") in wanted
                or chunk.metadata.get("old_material_code") in wanted
            ]
        return {"material_chunks": material_chunks[: request.limit]}

    def _retrieve_and_complete(self, state: MutableMapping[str, Any]) -> Dict[str, Any]:
        request: CompletionRequest = state["request"]
        fields: List[TargetField] = state["fields"]
        material_chunks: List[MaterialChunk] = state["material_chunks"]
        output_rows: List[Dict[str, str]] = []
        issues: List[CompletionIssue] = []

        for chunk in material_chunks:
            row, row_issues = self._complete_material_row(request.kb_id, chunk, fields)
            row["来源物料编号"] = chunk.metadata.get("material_code", "")
            row["来源旧物料号"] = chunk.metadata.get("old_material_code", "")
            row["来源Sheet"] = chunk.metadata.get("sheet_name", "")
            output_rows.append(row)
            issues.extend(row_issues)

        return {"output_rows": output_rows, "issues": issues}

    def _evaluate_intervention(self, state: MutableMapping[str, Any]) -> Dict[str, Any]:
        reasons = self.evaluate_human_intervention(state)
        return {
            "requires_human_intervention": bool(reasons),
            "intervention_reasons": reasons,
        }

    def _export_excel(self, state: MutableMapping[str, Any]) -> Dict[str, Any]:
        request: CompletionRequest = state["request"]
        fields: List[TargetField] = state["fields"]
        material_chunks: List[MaterialChunk] = state["material_chunks"]
        output_rows: List[Dict[str, str]] = state["output_rows"]
        issues: List[CompletionIssue] = state["issues"]
        issue_rows = [
            {
                "物料编号": issue.material_code,
                "字段": issue.field,
                "原因": issue.reason,
                "建议": issue.suggestion,
            }
            for issue in issues
        ]
        summary = pd.DataFrame(
            [
                {"指标": "知识库物料chunk数", "值": len(material_chunks)},
                {"指标": "目标字段数", "值": len(fields)},
                {"指标": "本次输出行数", "值": len(output_rows)},
                {"指标": "字段异常数", "值": len(issues)},
                {"指标": "是否需要人工介入", "值": "是" if issues else "否"},
                {"指标": "管道名称", "值": self.pipeline_name},
                {"指标": "chunk策略", "值": "excel-row-v1"},
            ]
        )
        self.writer.write_frames(
            request.output_file,
            {
                "补全结果": pd.DataFrame(output_rows),
                "异常明细": pd.DataFrame(issue_rows),
                "统计": summary,
            },
        )
        return {"output_file": request.output_file}

    def _complete_material_row(
        self,
        kb_id: str,
        chunk: MaterialChunk,
        fields: List[TargetField],
    ) -> tuple[Dict[str, str], List[CompletionIssue]]:
        source = chunk.structured
        available = list(source.keys())
        material_code = chunk.metadata.get("material_code") or chunk.metadata.get("old_material_code") or ""
        row: Dict[str, str] = {}
        issues: List[CompletionIssue] = []

        for field in fields:
            mapping = map_target_field(field.name, available)
            value = source.get(mapping.source_field, "") if mapping.source_field else ""
            if not value:
                value = self._retrieve_field_value(kb_id, material_code, field.name, source)
            value = self._normalize_boolean_field(field.name, value)
            row[field.name] = value
            if not value:
                issues.append(
                    CompletionIssue(
                        material_code=material_code,
                        field=field.name,
                        reason="未从结构化chunk或知识库检索到字段值",
                        suggestion="检查字段映射、chunk元数据或补充该字段的知识库文件",
                    )
                )
        return row, issues

    def _retrieve_field_value(
        self,
        kb_id: str,
        material_code: str,
        field_name: str,
        source: Dict[str, str],
    ) -> str:
        results = self.store.search(
            kb_id=kb_id,
            query=f"{material_code} {field_name}",
            top_k=3,
            filter_metadata={"row_type": "material_record"},
        )
        for result in results:
            structured = result.get("structured", {})
            mapping = map_target_field(field_name, list(structured.keys()))
            if mapping.source_field and structured.get(mapping.source_field):
                return structured[mapping.source_field]
        return source.get(field_name, "")

    def _normalize_boolean_field(self, field_name: str, value: str) -> str:
        if field_name in {"是否批次管理", "是否做批次管理"} and value:
            return "是" if value not in {"0", "false", "False", "否", "无", "N"} else "否"
        if field_name in {"是否版本管理", "是否做版本管控"} and value:
            return "是" if value not in {"0", "false", "False", "否", "无", "N"} else "否"
        return value
