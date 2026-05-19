from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Optional

from agent_framework.business.material_classification.chunker import MaterialClassificationChunker
from agent_framework.business.material_classification.excel_io import ExcelResultWriter
from agent_framework.business.material_classification.local_store import LocalKnowledgeStore
from agent_framework.business.material_classification.models import CompletionRequest, CompletionResult
from agent_framework.business.material_classification.pipeline import MaterialClassificationPipeline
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
        pipeline = MaterialClassificationPipeline(
            store=self.store,
            analyzer=self.analyzer,
            writer=self.writer,
        )
        return pipeline.invoke_completion(request)
