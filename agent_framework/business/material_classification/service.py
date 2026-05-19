from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Optional

import pandas as pd

from agent_framework.business.material_classification.chunker import MaterialClassificationChunker
from agent_framework.business.material_classification.excel_io import ExcelResultWriter
from agent_framework.business.material_classification.field_mapping import map_target_field
from agent_framework.business.material_classification.local_store import LocalKnowledgeStore
from agent_framework.business.material_classification.models import CompletionIssue, CompletionRequest, CompletionResult, MaterialChunk, TargetField
from agent_framework.business.material_classification.template import TargetTemplateAnalyzer


class MaterialClassificationAgent:
    def __init__(
        self,
        store: LocalKnowledgeStore | None = None,
        chunker: MaterialClassificationChunker | None = None,
        analyzer: TargetTemplateAnalyzer | None = None,
        writer: ExcelResultWriter | None = None,
    ):
        self.store = store or LocalKnowledgeStore()
        self.chunker = chunker or MaterialClassificationChunker()
        self.analyzer = analyzer or TargetTemplateAnalyzer()
        self.writer = writer or ExcelResultWriter()

    def create_knowledge_base(self, name: str, description: str = "") -> Dict:
        return self.store.create_knowledge_base(name=name, description=description)

    def list_knowledge_bases(self) -> List[Dict]:
        return self.store.list_knowledge_bases()

    def import_excel(self, kb_id: str, file_path: Path, source_type: str = "material_knowledge") -> Dict:
        chunks = self.chunker.chunk_file(kb_id, file_path, source_type=source_type)
        inserted = self.store.add_chunks(kb_id, chunks)
        return {
            "kb_id": kb_id,
            "file_path": str(file_path),
            "source_type": source_type,
            "chunk_count": len(chunks),
            "inserted_count": inserted,
            "strategy": "excel-row-v1",
        }

    def search(self, kb_id: str, query: str, top_k: int = 5, row_type: Optional[str] = None) -> List[Dict]:
        filter_metadata = {"row_type": row_type} if row_type else None
        return self.store.search(kb_id=kb_id, query=query, top_k=top_k, filter_metadata=filter_metadata)

    def complete(self, request: CompletionRequest) -> CompletionResult:
        fields = self.analyzer.extract_target_fields(request.template_file)
        material_chunks = self.store.list_chunks(request.kb_id, row_type="material_record")
        if request.material_codes:
            wanted = set(request.material_codes)
            material_chunks = [
                chunk
                for chunk in material_chunks
                if chunk.metadata.get("material_code") in wanted or chunk.metadata.get("old_material_code") in wanted
            ]
        material_chunks = material_chunks[: request.limit]

        output_rows: List[Dict[str, str]] = []
        issues: List[CompletionIssue] = []
        for chunk in material_chunks:
            row, row_issues = self._complete_material_row(request.kb_id, chunk, fields)
            row["来源物料编号"] = chunk.metadata.get("material_code", "")
            row["来源旧物料号"] = chunk.metadata.get("old_material_code", "")
            row["来源Sheet"] = chunk.metadata.get("sheet_name", "")
            output_rows.append(row)
            issues.extend(row_issues)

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
                {"指标": "知识库物料chunk数", "值": len(self.store.list_chunks(request.kb_id, row_type="material_record"))},
                {"指标": "目标字段数", "值": len(fields)},
                {"指标": "本次输出行数", "值": len(output_rows)},
                {"指标": "字段异常数", "值": len(issues)},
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
        return CompletionResult(
            output=request.output_file,
            rows=len(output_rows),
            fields=len(fields),
            exceptions=len(issues),
            metrics={"chunk_strategy": "excel-row-v1", "knowledge_chunks": len(material_chunks)},
        )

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
            if field.name in {"是否批次管理", "是否做批次管理"} and value:
                value = "是" if value not in {"0", "false", "False", "否", "无", "N"} else "否"
            if field.name in {"是否版本管理", "是否做版本管控"} and value:
                value = "是" if value not in {"0", "false", "False", "否", "无", "N"} else "否"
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

    def _retrieve_field_value(self, kb_id: str, material_code: str, field_name: str, source: Dict[str, str]) -> str:
        results = self.search(
            kb_id=kb_id,
            query=f"{material_code} {field_name}",
            top_k=3,
            row_type="material_record",
        )
        for result in results:
            structured = result.get("structured", {})
            mapping = map_target_field(field_name, list(structured.keys()))
            if mapping.source_field and structured.get(mapping.source_field):
                return structured[mapping.source_field]
        return source.get(field_name, "")
