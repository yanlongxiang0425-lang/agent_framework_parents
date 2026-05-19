from __future__ import annotations

import json
import re
import uuid
from dataclasses import asdict
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

from agent_framework.business.material_classification.excel_io import normalize_header
from agent_framework.business.material_classification.models import MaterialChunk


def _tokens(text: str) -> List[str]:
    normalized = normalize_header(text)
    ascii_tokens = re.findall(r"[A-Za-z0-9_]+", normalized.lower())
    chinese_tokens = re.findall(r"[\u4e00-\u9fff]{2,}", normalized)
    return ascii_tokens + chinese_tokens


class LocalKnowledgeStore:
    """Single-machine JSON knowledge store with deterministic lexical retrieval."""

    def __init__(self, root_dir: Path | str = "data/knowledge_bases"):
        self.root_dir = Path(root_dir)
        self.root_dir.mkdir(parents=True, exist_ok=True)

    def create_knowledge_base(self, name: str, description: str = "") -> Dict[str, Any]:
        kb_id = str(uuid.uuid4())
        kb_dir = self._kb_dir(kb_id)
        kb_dir.mkdir(parents=True, exist_ok=True)
        manifest = {"kb_id": kb_id, "name": name, "description": description, "chunk_count": 0}
        self._write_json(kb_dir / "manifest.json", manifest)
        self._write_json(kb_dir / "chunks.json", [])
        return manifest

    def list_knowledge_bases(self) -> List[Dict[str, Any]]:
        result = []
        for manifest_path in sorted(self.root_dir.glob("*/manifest.json")):
            result.append(self._read_json(manifest_path))
        return result

    def get_knowledge_base(self, kb_id: str) -> Dict[str, Any]:
        manifest_path = self._kb_dir(kb_id) / "manifest.json"
        if not manifest_path.exists():
            raise KeyError(f"knowledge base not found: {kb_id}")
        return self._read_json(manifest_path)

    def add_chunks(self, kb_id: str, chunks: Iterable[MaterialChunk]) -> int:
        self.get_knowledge_base(kb_id)
        path = self._kb_dir(kb_id) / "chunks.json"
        existing = self._read_json(path)
        by_id = {item["id"]: item for item in existing}
        for chunk in chunks:
            by_id[chunk.id] = asdict(chunk)
        ordered = list(by_id.values())
        self._write_json(path, ordered)
        manifest = self.get_knowledge_base(kb_id)
        manifest["chunk_count"] = len(ordered)
        self._write_json(self._kb_dir(kb_id) / "manifest.json", manifest)
        return len(ordered) - len(existing)

    def list_chunks(self, kb_id: str, row_type: Optional[str] = None) -> List[MaterialChunk]:
        self.get_knowledge_base(kb_id)
        raw_chunks = self._read_json(self._kb_dir(kb_id) / "chunks.json")
        chunks = [
            MaterialChunk(
                id=item["id"],
                kb_id=item["kb_id"],
                content=item["content"],
                metadata=item.get("metadata", {}),
                structured=item.get("structured", {}),
            )
            for item in raw_chunks
        ]
        if row_type:
            chunks = [chunk for chunk in chunks if chunk.metadata.get("row_type") == row_type]
        return chunks

    def search(
        self,
        kb_id: str,
        query: str,
        top_k: int = 5,
        filter_metadata: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, Any]]:
        query_tokens = _tokens(query)
        scored = []
        for chunk in self.list_chunks(kb_id):
            metadata = chunk.metadata or {}
            if filter_metadata and any(metadata.get(key) != value for key, value in filter_metadata.items()):
                continue
            haystack = normalize_header(chunk.content + " " + json.dumps(metadata, ensure_ascii=False))
            score = 0.0
            for token in query_tokens:
                if token and token in haystack.lower():
                    score += 1.0
            if metadata.get("field_name") and normalize_header(metadata["field_name"]) in normalize_header(query):
                score += 3.0
            if metadata.get("material_code") and str(metadata["material_code"]) in query:
                score += 4.0
            if metadata.get("old_material_code") and str(metadata["old_material_code"]) in query:
                score += 4.0
            if score > 0:
                scored.append({"chunk": chunk, "score": score})
        scored.sort(key=lambda item: item["score"], reverse=True)
        return [
            {
                "id": item["chunk"].id,
                "content": item["chunk"].content,
                "metadata": item["chunk"].metadata,
                "structured": item["chunk"].structured,
                "score": item["score"],
            }
            for item in scored[:top_k]
        ]

    def _kb_dir(self, kb_id: str) -> Path:
        return self.root_dir / kb_id

    def _read_json(self, path: Path) -> Any:
        with path.open("r", encoding="utf-8") as file:
            return json.load(file)

    def _write_json(self, path: Path, data: Any) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8") as file:
            json.dump(data, file, ensure_ascii=False, indent=2)
